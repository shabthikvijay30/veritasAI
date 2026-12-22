# VeritasAI — Live Hackathon Demo Guide & Pre-Flight Checklist

## 1. Pre-Flight Deployment Checklist

- [ ] `.env` exists in `VeritasAI/.env` with valid `GEMINI_API_KEY` and `TAVILY_API_KEY`
- [ ] `GET http://127.0.0.1:8000/api/health` returns `"status": "healthy"`, `"database": "connected"`, `"gemini_configured": true`, `"tavily_configured": true`
- [ ] Frontend dev server (`npm --prefix frontend run dev`) running at `http://localhost:5173`
- [ ] Backend test suite green (`74 passed`) and frontend build/tests green (`17 passed`)
- [ ] Optional: Pre-run 2–3 investigations before going on stage so Dashboard charts (`Verdict Distribution`, `Investigations Over Time`) look rich immediately on screen.

---

## 2. 3-Minute Live Demo Script

1. **Open Dashboard (`/dashboard`):**
   - Point out the 5 metric cards (`Total`, `Supported`, `Refuted`, `Mixed`, `Insufficient Evidence`) and Recharts visualizations (`Investigations Over Time`, `Verdict Distribution`).
   - Emphasize that this is an analytical intelligence console, not a chatbot.
2. **Navigate to New Investigation (`/new-investigation`):**
   - Show character validation (`10–600` chars) and select or paste a viral claim.
   - Click **Start Investigation**.
3. **Watch Live Agent Execution (`/investigation/:id`):**
   - Highlight the **Live Connected** WebSocket indicator, real-time progress bar, and 6-stage timeline (`Claim Received → Research → Evidence Merge → Analysis → Judge → Completed`).
   - Point out **PRO Researcher** and **CON Researcher** running in parallel (`PRO || CON`) with live duration and source counts.
   - Show the **Live Activity Feed** updating newest-first as evidence is found, deduplicated, audited by the **Critical Analyst**, and sent to the **Judge**.
4. **Inspect the Final Judge Verdict:**
   - Show the Verdict badge, confidence progress bar, summary, reasoning, decisive factors, and explicit limitations/uncertainty.
   - Demonstrate **Copy** and **Export `.md`** actions.
5. **Explore Debate & Critical Analyst Review:**
   - Compare **Supporting Arguments (PRO)** vs **Opposing Arguments (CON)** with grounded `EVID-NNN` chips.
   - Show **Critical Analyst Observations** (source quality, asymmetry assessment, duplicate/weak flags).
6. **Open Real Source Citations in Evidence Explorer:**
   - Filter evidence by `SUPPORTING` / `OPPOSING`, inspect deterministic credibility scores (`0–100`), and click **Open Source** to open the actual retrieved URL in a new tab.
   - Reiterate: *Every citation is verified against the retrieved Evidence Registry—zero fabricated URLs or dates.*

---

## 3. Sample Claims for All Four Verdict Categories

| Expected Verdict | Sample Claim for Live Demo |
|---|---|
| `SUPPORTED` | `Regular aerobic exercise reduces resting systolic blood pressure in adults.` |
| `REFUTED` | `5G cellular towers transmit viral infections between humans.` |
| `MIXED` | `Drinking four cups of coffee daily completely prevents cardiovascular disease.` |
| `INSUFFICIENT_EVIDENCE` | `A secret ocean beneath Phobos's south pole powers seasonal Martian dust storms.` |
