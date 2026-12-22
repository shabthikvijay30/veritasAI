# VeritasAI Settings & Diagnostics Guide

## 1. Overview

The **Settings** page (`/settings`) provides workspace appearance controls, persisted investigation & evidence preferences, live backend AI/infrastructure service status, on-demand system diagnostics, and environment metadata—without exposing any API keys, secrets, or tokens.

---

## 2. Backend Endpoints

### `GET /api/settings/system-status`

Returns secret-free boolean readiness flags and runtime metadata:

```json
{
  "gemini": true,
  "tavily": true,
  "database": true,
  "langgraph": true,
  "websocket": true,
  "version": "1.0.0",
  "environment": "Development",
  "server_time": "2026-12-22T06:00:00+00:00"
}
```

### `GET /api/settings/diagnostics`

Executes a safe diagnostic pass across configuration, SQLite connectivity, LangGraph `StateGraph` initialization, and WebSocket `ConnectionManager` readiness:

```json
{
  "healthy": true,
  "environment": "Development",
  "version": "1.0.0",
  "checked_at": "2026-12-22T06:00:00+00:00",
  "checks": [
    {
      "key": "gemini",
      "label": "Gemini configured",
      "passed": true,
      "status_text": "✓ Gemini configured",
      "explanation": "Google Gemini client is configured using model gemini-3.5-flash-lite."
    }
  ]
}
```

---

## 3. Preference Storage (`localStorage`)

All user-configurable settings persist client-side in `localStorage` and apply immediately:

| Storage Key | Contents |
|---|---|
| `veritasai.theme` | `"light" \| "dark" \| "system"` (resolved against `prefers-color-scheme` when `"system"`) |
| `veritasai.preferences` | JSON object containing `maxSearchResults` (`5 \| 10 \| 15 \| 20`), `researchTimeoutSeconds` (`10–60`), `enableFollowUpResearch`, `retryFailedSearches`, `minCredibilityScore` (`0–100`), `deduplicateSources`, `allowLowCredibilitySources`, `showDuplicateEvidence` |

---

## 4. Frontend Components (`frontend/src/components/settings/`)

- `SettingCard.tsx` — glassmorphic section card wrapper
- `ToggleSetting.tsx` — accessible ARIA switch toggle
- `AppearanceSettings.tsx` — Light / Dark / System selector
- `InvestigationSettings.tsx` — search depth, timeout slider, follow-up & retry toggles
- `EvidenceSettings.tsx` — credibility slider & duplicate/low-credibility toggles
- `ServiceStatusCard.tsx` — live Gemini, Tavily, LangGraph, SQLite, and WebSocket status cards
- `DiagnosticsPanel.tsx` — on-demand `Run System Check` diagnostic checklist
- `AboutPanel.tsx` — platform stack & environment metadata
