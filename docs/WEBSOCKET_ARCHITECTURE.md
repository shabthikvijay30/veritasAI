# VeritasAI WebSocket Architecture (Phase 7)

## 1. Architecture Overview

Phase 7 adds real-time execution streaming over `/ws/investigations/{investigation_id}` without altering any AI agents, LangGraph workflow logic, database schema, or REST API endpoints.

```text
InvestigationService.execute_investigation()
  │
  ▼
ProgressService.execute_with_progress()
  ├── Wraps injected agents with non-invasive _ObservedAgentProxy
  └── Streams build_workflow(deps).astream(state, stream_mode="updates")
        │
        ▼
  EventBroadcaster.publish()  ──►  ConnectionManager.broadcast(room=investigation_id)
                                      ├── Buffers ordered history per room (for late joiners)
                                      └── Pushes JSON WebSocketEvent to all connected clients
```

---

## 2. Backend Modules (`backend/app/`)

- `websocket/events.py` — `WebSocketEventType` enum (all 18 event types) & `WebSocketEvent` Pydantic model (`event_type`, `investigation_id`, `timestamp`, `agent`, `status`, `message`, `progress`, `payload`).
- `websocket/manager.py` — `ConnectionManager`: room management keyed by `investigation_id`, multi-viewer broadcast, in-room replay buffer for late-joining tabs, heartbeat helper, and dead-socket auto-cleanup.
- `websocket/broadcaster.py` — `EventBroadcaster`: typed publish API plus `queue_low_priority()` / `flush_low_priority()` batching to prevent flooding clients.
- `websocket/routes.py` — `WS /ws/investigations/{investigation_id}`: validates UUID (`1008` close on invalid ID), connects client with history replay, emits periodic `heartbeat` frames (`20s`), and cleans up cleanly on disconnect.
- `services/progress_service.py` — `ProgressService`: drives the unmodified Phase 4 LangGraph `StateGraph` via `astream(..., stream_mode="updates")` and emits monotonic progress updates:
  - `investigation_started` (`5%`)
  - `claim_normalized` (`10%`)
  - `agent_started` / `evidence_found` / `agent_completed` (`15% → 25% → 40%`)
  - `evidence_processed` / `evidence_deduplicated` (`50% → 55%`)
  - `analyst_started` / `analyst_completed` (`60% → 70%`)
  - `follow_up_started` / `follow_up_completed` (`75% → 80%`)
  - `judge_started` / `judge_completed` (`82% → 90%`)
  - `investigation_completed` (`100%`, emitted *after* SQLite persistence commits so REST refresh is immediately consistent)

---

## 3. Frontend Integration (`frontend/src/`)

- `services/websocket.ts` — `InvestigationWebSocketClient` built on the native `WebSocket` API with `http(s) -> ws(s)` URL resolution, connection timeout (`10s`), exponential-backoff auto-reconnect (up to 5 attempts), and clean disposal on terminal completion or unmount.
- `hooks/useInvestigationStream.ts` — React hook maintaining live `progress`, `currentStage`, 4 `AgentRuntimeState` cards, newest-first `activityFeed`, raw `eventLog`, and `onCompleted` callback.
- `components/monitor/`:
  - `LiveAgentMonitor.tsx` — orchestrates the monitor panel, live connection status pill, reconnect button, and graceful degradation banner.
  - `ProgressTracker.tsx` — real-time stage progress bar.
  - `Timeline.tsx` — 6-stage visual pipeline (`Claim Received → Research → Evidence Merge → Analysis → Judge → Completed`).
  - `AgentCard.tsx` — per-agent card (`PRO Researcher`, `CON Researcher`, `Critical Analyst`, `Judge`) displaying live status, activity, duration, and evidence count.
  - `ActivityFeed.tsx` — newest-first real-time event feed.
  - `EventLog.tsx` — expandable structured WebSocket frame log.
- `pages/Investigation.tsx` — opens the live WebSocket stream when viewing an active (`PENDING`/`RUNNING`) investigation and automatically refreshes the REST report upon `investigation_completed`.
