# 🛡️ VeritasAI – Multi-Agent Truth Intelligence System

**AIAgentathon 2026 | Problem Statement AGX-06 – Fact-check and Debate Agents**

VeritasAI is an AI-powered multi-agent fact-checking platform that investigates viral claims using autonomous AI agents instead of relying on a single language model response.

The system performs independent evidence gathering, critical analysis, and evidence-based decision making to produce transparent, explainable fact-checking reports.

---

# 🚀 Overview

Users submit a claim, news headline, social media post, or controversial statement.

VeritasAI launches four specialized AI agents that work together through a LangGraph workflow:

- 🔍 **PRO Researcher** — Collects evidence supporting the claim.
- 🛡️ **CON Researcher** — Collects evidence opposing the claim.
- ⚖️ **Critical Analyst** — Evaluates evidence quality, credibility, duplicates, fallacies, and inconsistencies.
- 👨‍⚖️ **Judge** — Reviews all findings and produces the final evidence-backed verdict.

Unlike traditional chatbots, VeritasAI separates research, analysis, and decision-making into independent agents to improve transparency and reduce bias.

---

# ✨ Features

- 🤖 Four specialized AI agents
- 🔄 LangGraph orchestration
- 🌐 Real-time Tavily web search
- 🧠 Google Gemini reasoning
- 📚 Evidence extraction and normalization
- 🏷️ Automatic claim categorization
- 📊 Evidence credibility scoring
- 🔗 Source validation and deduplication
- 📡 Live WebSocket agent monitoring
- 📈 Interactive analytics dashboard
- 🗂️ Investigation history
- 📄 Markdown report export
- ⚡ Parallel research execution
- 🧪 Comprehensive automated testing

---

# 🏗️ System Architecture

```text
                  User Claim
                       │
                       ▼
             Claim Normalization
                       │
                       ▼
             Claim Categorization
                       │
                       ▼
        ┌─────────────────────────┐
        │                         │
        ▼                         ▼
 PRO Researcher             CON Researcher
        │                         │
        └────────────┬────────────┘
                     ▼
            Evidence Processing
                     │
                     ▼
            Critical Analyst
                     │
                     ▼
                  Judge
                     │
                     ▼
             Final Investigation
                     │
                     ▼
          SQLite + Dashboard + History
```

---

# 🤖 Multi-Agent Workflow

## 1. PRO Researcher

- Searches for evidence supporting the claim
- Uses Tavily Search
- Extracts relevant findings
- Summarizes supporting arguments

---

## 2. CON Researcher

- Independently searches for contradictory evidence
- Finds alternative explanations
- Detects misleading interpretations
- Summarizes opposing arguments

---

## 3. Critical Analyst

The analyst does **not** decide whether the claim is true or false.

Instead, it evaluates:

- Source credibility
- Duplicate sources
- Citation correctness
- Logical fallacies
- Weak evidence
- Outdated information
- Missing context
- Evidence balance

It produces an Analyst Report for the Judge.

---

## 4. Judge

The Judge combines:

- Original claim
- PRO findings
- CON findings
- Analyst observations

Possible verdicts:

- ✅ Supported
- ❌ Refuted
- ⚠️ Mixed
- ❓ Insufficient Evidence

---

# 🛠️ Technology Stack

## Backend

- Python
- FastAPI
- LangGraph
- Google Gemini API
- Tavily Search API
- SQLAlchemy
- SQLite
- Pydantic
- Structlog

## Frontend

- React
- TypeScript
- Vite
- Tailwind CSS
- Recharts
- Lucide React

## Communication

- REST API
- WebSockets

---

# 📂 Project Structure

```text
backend/
    app/
        agents/
        api/
        config/
        core/
        db/
        graph/
        middleware/
        schemas/
        services/
        websocket/

frontend/
    src/
        components/
        hooks/
        pages/
        services/
```

---

# 🔄 Investigation Flow

1. User submits a claim.
2. Claim is normalized.
3. Claim category is identified.
4. PRO and CON researchers execute in parallel.
5. Evidence is validated and deduplicated.
6. Critical Analyst evaluates evidence quality.
7. Judge generates the final verdict.
8. Results are saved.
9. Dashboard updates in real time.

---

# 📊 Dashboard

The dashboard includes:

- Investigation statistics
- Verdict distribution
- Category distribution
- Recent investigations
- Live agent activity
- Evidence explorer
- Investigation history
- System health

---

# 📡 Live Monitoring

Watch every stage of an investigation in real time:

- Claim received
- Research started
- Evidence collected
- Analysis completed
- Judge decision
- Investigation completed

---

# 🔐 Security

- Environment variable management
- API key protection
- URL validation
- Prompt injection protection
- Structured error handling
- Retry policies
- Timeout handling
- Source validation
- Safe external content processing

---

# 🧪 Testing

The project includes automated tests for:

- Individual AI agents
- Tavily integration
- Gemini integration
- LangGraph workflow
- REST API
- WebSockets
- Database
- Evidence processing
- Deduplication
- End-to-end investigations

---

# 🚀 Running the Project

## Backend

```bash
cd backend

pip install -r requirements.txt

cp .env.example .env
```

Add your API keys:

```env
GEMINI_API_KEY=your_gemini_key
TAVILY_API_KEY=your_tavily_key
```

Start the backend:

```bash
uvicorn app.main:app --reload
```

---

## Frontend

```bash
cd frontend

npm install

npm run dev
```

---

# 📸 Demonstration

Example workflow:

1. Submit a claim.
2. Watch the PRO and CON researchers gather evidence.
3. Observe the Critical Analyst evaluate source quality.
4. Follow the Judge's reasoning.
5. Review the evidence-backed verdict.
6. Explore citations and
