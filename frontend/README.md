# VeritasAI Frontend (Phase 6)

React + TypeScript + Tailwind CSS + Recharts intelligence dashboard powered by the Phase 5 FastAPI REST API.

> **Scope:** Phase 6 implements the REST-driven dashboard, claim submission, investigation report, evidence explorer, and history management. WebSockets and live monitoring are intentionally excluded from this phase.

---

## Folder Structure

```text
frontend/src/
├── App.tsx
├── main.tsx
├── index.css
├── router/
│   └── index.tsx
├── types/
│   └── investigation.ts
├── services/
│   ├── apiClient.ts
│   └── investigationApi.ts
├── hooks/
│   ├── useHistory.ts
│   ├── useInvestigation.ts
│   └── useTheme.tsx
├── utils/
│   └── format.ts
├── pages/
│   ├── Dashboard.tsx
│   ├── NewInvestigation.tsx
│   ├── Investigation.tsx
│   ├── History.tsx
│   ├── About.tsx
│   └── NotFound.tsx
├── components/
│   ├── common/
│   │   ├── Badge.tsx
│   │   ├── Card.tsx
│   │   ├── EmptyState.tsx
│   │   ├── ErrorBanner.tsx
│   │   ├── LoadingSpinner.tsx
│   │   ├── MetricCard.tsx
│   │   ├── ProgressBar.tsx
│   │   ├── SearchBox.tsx
│   │   ├── SectionHeader.tsx
│   │   └── StatusChip.tsx
│   ├── layout/
│   │   ├── AppLayout.tsx
│   │   ├── Footer.tsx
│   │   ├── Sidebar.tsx
│   │   └── TopBar.tsx
│   ├── dashboard/
│   │   ├── InvestigationTrendChart.tsx
│   │   ├── QuickActions.tsx
│   │   ├── RecentInvestigations.tsx
│   │   └── VerdictDistributionChart.tsx
│   ├── investigation/
│   │   ├── AnalystObservationsSection.tsx
│   │   ├── DebateArgumentsSection.tsx
│   │   └── InvestigationSummaryHeader.tsx
│   ├── evidence/
│   │   ├── EvidenceCard.tsx
│   │   └── EvidenceExplorer.tsx
│   ├── verdict/
│   │   └── VerdictPanel.tsx
│   └── history/
│       └── HistoryTable.tsx
└── test/
    ├── setupTests.ts
    ├── investigationApi.test.ts
    ├── routing.test.tsx
    ├── NewInvestigation.test.tsx
    └── Pages.test.tsx
```

---

## Component Hierarchy

```text
App (ThemeProvider)
└── RouterProvider
    └── AppLayout (Sidebar + TopBar + Main + Footer)
        ├── Dashboard (useHistory)
        │   ├── MetricCard × 5
        │   ├── QuickActions
        │   ├── InvestigationTrendChart (Recharts AreaChart)
        │   ├── VerdictDistributionChart (Recharts PieChart)
        │   └── RecentInvestigations
        ├── NewInvestigation
        │   └── Claim form (10–600 char validation, counter, sample claims)
        ├── Investigation (useInvestigation)
        │   ├── InvestigationSummaryHeader
        │   ├── VerdictPanel (ProgressBar + decisive factors + limitations)
        │   ├── DebateArgumentsSection (PRO vs CON)
        │   ├── AnalystObservationsSection
        │   └── EvidenceExplorer (SearchBox + stance filter + EvidenceCard[])
        ├── History (useHistory)
        │   ├── SearchBox + Verdict filter
        │   └── HistoryTable (Open Report + Delete)
        ├── About
        └── NotFound (404)
```

---

## API Integration

Configured via `VITE_API_BASE_URL` in [apiClient.ts](file:///Users/shabthikvijay/Desktop/VeritasAI/frontend/src/services/apiClient.ts) (defaults to `http://localhost:8000`) and consumed through [investigationApi.ts](file:///Users/shabthikvijay/Desktop/VeritasAI/frontend/src/services/investigationApi.ts):

- `getHistory(params)` → `GET /api/investigations`
- `getInvestigation(id)` → `GET /api/investigations/{id}`
- `createInvestigation({ claim })` → `POST /api/investigations`
- `deleteInvestigation(id)` → `DELETE /api/investigations/{id}`
- `getHealth()` → `GET /api/health`

---

## Commands

```bash
npm install
npm run dev      # Start Vite dev server on :5173
npm run lint     # ESLint + TypeScript lint checks
npm run test     # Vitest + React Testing Library suite
npm run build    # tsc -b && vite build
```
