# VeritasAI — Multi-Agent Truth Intelligence System

> **THIRAN Hackathon 2026 | Problem Statement: AGX-06 — Fact-check and Debate Agents**

VeritasAI is a full-stack multi-agent fact-checking platform where independent AI researchers investigate viral claims using real web search, build opposing evidence-grounded cases, undergo forensic review by a Critical Analyst, and receive a calibrated verdict from a Judge agent—with real-time LangGraph execution streamed over WebSockets to a dark intelligence dashboard.

---

## Architecture Overview

```text
┌───────────────────────────────────────────────────────────────────────────┐
│                 React + TypeScript + Tailwind + Recharts                  │
│   Dashboard │ New Investigation │ Live Monitor │ Report │ Evidence │ Hist  │
└───────────────────┬────────────────────────────────────▲──────────────────┘
                    │ REST (Axios)                       │ WebSocket (Native)
                    ▼                                    │ /ws/investigations/{id}
┌───────────────────────────────────────────────────────────────────────────┐
│                        FastAPI Backend (Python 3.12+)                     │
│  REST Routes (/api/*) ──► InvestigationService ──► ProgressService        │
│                                 │                       │                 │
│                                 ▼                       ▼                 │
│                       SQLite (WAL Mode)     LangGraph StateGraph          │
│                     investigations          ├─ normalize_claim            │
│                     evidence                ├─ parallel_research (PRO∥CON)│
│                     agent_logs              ├─ merge_evidence (EVID-NNN)  │
│                                             ├─ critical_analyst           │
│                                             ├─ targeted_research (<=1)    │
│                                             └─ judge ──► complete         │
└───────────────────────────────────┬───────────────────────────────────────┘
                                    │
             ┌──────────────────────┴──────────────────────┐
             ▼                                             ▼
    Google Gemini API                               Tavily Search API
  (gemini-2.5-flash JSON)                        (TTL-cached web search)
```

---

## Folder Structure

```text
VeritasAI/
├── .env.example
├── .gitignore
├── README.md
├── docs/
│   ├── DEMO_GUIDE.md
│   ├── TEST_REPORT.md
│   └── WEBSOCKET_ARCHITECTURE.md
├── backend/
│   ├── requirements.txt
│   ├── app/
│   │   ├── main.py                     # FastAPI bootstrap, lifespan, CORS, routers
│   │   ├── api/
│   │   │   ├── router.py
│   │   │   └── routes/                 # health.py, investigations.py, history.py
│   │   ├── agents/                     # BaseAgent, PRO, CON, CriticalAnalyst, Judge + prompts/
│   │   ├── config/                     # settings.py (Pydantic BaseSettings)
│   │   ├── core/                       # logging.py (structlog), exceptions.py
│   │   ├── db/                         # database.py, models.py, session.py, crud.py
│   │   ├── graph/                      # state.py, conditions.py, router.py, nodes.py, workflow.py, execution.py
│   │   ├── middleware/                 # request_logging.py
│   │   ├── schemas/                    # ai.py, search.py, evidence.py, debate.py, agent.py, api.py, investigation.py
│   │   ├── services/                   # gemini_client.py, tavily_client.py, search_service.py,
│   │   │                               # source_validator.py, credibility_service.py, evidence_processor.py,
│   │   │                               # investigation_service.py, progress_service.py
│   │   ├── utils/                      # retry.py, url_utils.py, time.py
│   │   └── websocket/                  # events.py, manager.py, broadcaster.py, routes.py
│   └── tests/                          # 74 unit, integration, WebSocket, and E2E tests
└── frontend/
    ├── package.json
    ├── vite.config.ts
    ├── vitest.config.ts
    ├── tailwind.config.js
    ├── README.md
    └── src/
        ├── App.tsx
        ├── main.tsx
        ├── router/index.tsx
        ├── types/                      # investigation.ts, websocket.ts
        ├── services/                   # apiClient.ts, investigationApi.ts, websocket.ts
        ├── hooks/                      # useHistory.ts, useInvestigation.ts, useInvestigationStream.ts, useDebouncedValue.ts
        ├── pages/                      # Dashboard.tsx, NewInvestigation.tsx, Investigation.tsx, History.tsx, About.tsx, NotFound.tsx
        ├── components/                 # common/, layout/, dashboard/, investigation/, evidence/, verdict/, history/, monitor/
        └── test/                       # 17 Vitest + React Testing Library tests
```

---

## Installation & Environment Setup

### Prerequisites
- **Python 3.12+**
- **Node.js 18+** and `npm`
- **Google Gemini API key** and **Tavily Search API key**

### 1. Configure Environment Variables

```bash
cp .env.example .env
cp frontend/.env.example frontend/.env
```

Edit `.env` and set your keys (never commit `.env`):

```env
GEMINI_API_KEY=your_gemini_api_key
TAVILY_API_KEY=your_tavily_api_key
GEMINI_MODEL=gemini-2.5-flash
DATABASE_URL=sqlite:///./veritasai.db
CORS_ORIGINS=http://localhost:5173,http://127.0.0.1:5173
```

### 2. Start the Backend

```bash
cd backend
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

- API Base: `http://127.0.0.1:8000`
- Swagger UI: `http://127.0.0.1:8000/docs`
- WebSocket: `ws://127.0.0.1:8000/ws/investigations/{investigation_id}`

### 3. Start the Frontend

```bash
cd frontend
npm install
npm run dev
```

- App URL: `http://localhost:5173`

---

## LangGraph Workflow Explanation

1. **`normalize_claim` (10%):** Cleans whitespace, unicode punctuation, and repeated symbols while preserving meaning. Aborts cleanly on empty input.
2. **`parallel_research` (15% → 40%):** Runs **PRO Researcher** and **CON Researcher** concurrently (`asyncio.gather`). Each generates queries, searches via Tavily (`SearchService` with 5-min TTL cache), converts sources through `EvidenceProcessor` + `SourceValidator` + `CredibilityService`, and produces citation-grounded arguments. Isolated per-node retries ensure one transient failure does not restart the other agent.
3. **`merge_evidence` (50% → 55%):** Canonicalizes URLs, deduplicates identical/syndicated sources across PRO and CON, assigns collision-free `EVID-001`, `EVID-002`, ... IDs, and remaps per-side argument citations.
4. **`critical_analyst` (60% → 70%):** Combines deterministic audits (duplicates, duplicate domains, sources >5 years old, weak credibility <50, ungrounded citations) with Gemini analysis (logical fallacies, unsupported conclusions, citation mismatches, asymmetry).
5. **Conditional Follow-up (`targeted_research`, 75% → 80%):** If `needs_followup_research == true` and `follow_up_count < 1`, runs targeted gap queries once, merges new sources without breaking existing IDs, and re-runs `critical_analyst`.
6. **`judge` (82% → 90%):** Evaluates all evidence, PRO/CON arguments, and Analyst observations to issue one verdict (`SUPPORTED`, `REFUTED`, `MIXED`, or `INSUFFICIENT_EVIDENCE`). Deterministic guardrails strip fabricated IDs and force `INSUFFICIENT_EVIDENCE` if zero valid citations remain.
7. **`complete_investigation` (100%):** Finalizes status, duration, SQLite persistence, and emits `investigation_completed` over WebSocket.

---

## REST & WebSocket API Reference

| Method / Protocol | Path | Description |
|---|---|---|
| `GET` | `/api/health` | Service status, SQLite connectivity, and API key configuration flags |
| `POST` | `/api/investigations` | Submit `{ "claim": "..." }` (10–600 chars) → `202 Accepted` `{ investigation_id, status, claim, started_at }` |
| `GET` | `/api/investigations` | Paginated history (`?limit=&offset=&status=&verdict=&q=`) |
| `GET` | `/api/investigations/{id}` | Full report (`evidence`, `agent_logs`, `report` with PRO/CON/Analyst/Judge payloads) |
| `DELETE` | `/api/investigations/{id}` | Cascade-delete investigation, evidence, and logs |
| `WS` | `/ws/investigations/{id}` | Real-time JSON event stream (`WebSocketEvent`) with history replay & 20s heartbeat |

---

## Running Tests

```bash
# Backend (74 tests)
backend/.venv/bin/pytest backend/tests -v

# Frontend lint, tests (17 tests), and production build
npm --prefix frontend run lint && npm --prefix frontend test && npm --prefix frontend run build
```

---

## Troubleshooting

- **Backend returns `GEMINI_NOT_CONFIGURED` or `TAVILY_NOT_CONFIGURED`:** Verify `.env` exists in the project root (`VeritasAI/.env`) with valid `GEMINI_API_KEY` and `TAVILY_API_KEY`, then restart Uvicorn.
- **CORS error in browser:** Ensure `CORS_ORIGINS` in `.env` includes the exact frontend origin (`http://localhost:5173`).
- **Frontend cannot reach backend:** Confirm `VITE_API_BASE_URL` in `frontend/.env` (default `http://localhost:8000`) matches the running FastAPI port.
- **SQLite locked warning:** Restart backend cleanly; WAL mode (`PRAGMA journal_mode=WAL; busy_timeout=5000`) is enabled automatically on startup.
- **WebSocket shows "Stream Disconnected":** Check backend logs; `Investigation.tsx` automatically degrades gracefully and allows manual `Refresh` via REST.
