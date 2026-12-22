
# VeritasAI – Multi-Agent Truth Intelligence System

> **Evidence-driven multi-agent fact-checking using LangGraph, Google Gemini, and Tavily Search.**

![Python](https://img.shields.io/badge/Python-3.11-blue)
![FastAPI](https://img.shields.io/badge/FastAPI-0.115-green)
![React](https://img.shields.io/badge/React-19-61DAFB)
![TypeScript](https://img.shields.io/badge/TypeScript-5.0-3178C6)
![LangGraph](https://img.shields.io/badge/LangGraph-Multi--Agent-purple)
![License](https://img.shields.io/badge/License-MIT-lightgrey)

---

## Overview

**VeritasAI** is a multi-agent AI fact-checking platform developed for **AIAgentathon 2026** under the **AGX-06 – Fact-check and Debate Agents** problem statement.

Unlike traditional AI assistants that rely on a single Large Language Model (LLM), VeritasAI orchestrates multiple specialized AI agents that independently research, analyze, evaluate, and debate evidence before producing a transparent, evidence-backed verdict.

The platform combines **Google Gemini**, **Tavily Search**, and **LangGraph** to deliver explainable fact-checking with complete evidence traceability.

---

# Features

- Multi-Agent AI Architecture
- Parallel Evidence Collection
- LangGraph Workflow Orchestration
- Google Gemini Integration
- Tavily Real-Time Search
- Automatic Claim Categorization
- Source Credibility Analysis
- Evidence Deduplication
- Critical Evidence Review
- Evidence-backed Verdict Generation
- Investigation History
- Live WebSocket Monitoring
- Interactive Analytics Dashboard
- SQLite Persistence
- REST API
- Comprehensive Automated Testing

---

# System Architecture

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
        ┌─────────────────────────────────┐
        │                                 │
        ▼                                 ▼
 PRO Researcher                    CON Researcher
        │                                 │
        └───────────────┬─────────────────┘
                        ▼
               Evidence Processing
                        │
                        ▼
               Critical Analyst
                        │
                        ▼
                   Judge Agent
                        │
                        ▼
                 Final Investigation
                        │
                        ▼
          SQLite + Dashboard + History
```

---

# Multi-Agent Workflow

## 1. PRO Researcher

Responsible for gathering evidence supporting the submitted claim.

Responsibilities

- Searches supporting evidence
- Collects trusted sources
- Generates supporting arguments
- References evidence IDs

---

## 2. CON Researcher

Responsible for independently challenging the submitted claim.

Responsibilities

- Searches contradictory evidence
- Finds alternative explanations
- Detects misleading claims
- Generates opposing arguments

---

## 3. Critical Analyst

The Critical Analyst **does not determine whether the claim is true or false**.

Instead, it evaluates the quality and reliability of the collected evidence.

Responsibilities

- Source credibility analysis
- Duplicate evidence detection
- Citation verification
- Logical fallacy detection
- Weak evidence identification
- Outdated source detection
- Missing context analysis
- Evidence balance assessment

The analyst produces an **Analyst Report** that is forwarded to the Judge.

---

## 4. Judge

The Judge reviews

- Original claim
- PRO findings
- CON findings
- Critical Analyst report

The Judge produces one of the following verdicts

- Supported
- Refuted
- Mixed
- Insufficient Evidence

along with

- Confidence Score
- Explanation
- Supporting Evidence
- Opposing Evidence
- Final Reasoning

---

# Technology Stack

## Backend

- Python
- FastAPI
- LangGraph
- SQLAlchemy
- SQLite
- Pydantic
- Structlog
- Google Gemini API
- Tavily Search API

## Frontend

- React
- TypeScript
- Vite
- Tailwind CSS
- Recharts
- Lucide React
- Axios

## Communication

- REST API
- WebSockets

---

# Project Structure

```text
backend/
│
├── app/
│   ├── agents/
│   ├── api/
│   ├── config/
│   ├── core/
│   ├── db/
│   ├── graph/
│   ├── middleware/
│   ├── schemas/
│   ├── services/
│   ├── utils/
│   └── websocket/
│
└── tests/

frontend/
│
├── src/
│   ├── components/
│   ├── hooks/
│   ├── pages/
│   ├── services/
│   └── utils/
```

---

# Investigation Workflow

1. User submits a claim.
2. Claim is normalized.
3. Claim category is detected.
4. PRO and CON researchers execute in parallel.
5. Evidence is collected and validated.
6. Duplicate evidence is removed.
7. Source credibility is calculated.
8. Critical Analyst evaluates evidence quality.
9. Judge produces the final verdict.
10. Investigation is stored in SQLite.
11. Dashboard updates in real time.

---

# API Endpoints

| Method | Endpoint | Description |
|---------|----------|-------------|
| GET | `/api/health` | Health Check |
| POST | `/api/investigations` | Create Investigation |
| GET | `/api/investigations` | Investigation History |
| GET | `/api/investigations/{id}` | Investigation Details |
| DELETE | `/api/investigations/{id}` | Delete Investigation |

---

# Dashboard Features

The dashboard provides

- Investigation Statistics
- Verdict Distribution
- Claim Category Distribution
- Recent Investigations
- Live Agent Monitoring
- Evidence Explorer
- Investigation History
- System Status
- Analytics

---

# Live Investigation Monitoring

VeritasAI streams investigation progress in real time using WebSockets.

Users can monitor

- Claim received
- Research started
- Evidence collection
- Critical analysis
- Judge evaluation
- Investigation completed

without refreshing the page.

---

# Security

The platform incorporates several security mechanisms.

- Prompt Injection Protection
- URL Validation
- Environment Variable Management
- API Key Protection
- Structured Error Handling
- Request Correlation
- Retry Policies
- Timeout Handling
- Evidence Validation
- Source Verification

---

# Installation

## Clone the Repository

```bash
git clone https://github.com/yourusername/VeritasAI.git

cd VeritasAI
```

---

## Backend Setup

```bash
cd backend

pip install -r requirements.txt
```

Create a `.env` file.

```env
GEMINI_API_KEY=your_gemini_api_key

TAVILY_API_KEY=your_tavily_api_key
```

Start the backend.

```bash
uvicorn app.main:app --reload
```

---

## Frontend Setup

```bash
cd frontend

npm install

npm run dev
```

---

# Running Tests

Backend

```bash
pytest
```

Frontend

```bash
npm test
```

---

# Example Claims

### Supported

> Lionel Messi won the FIFA World Cup with Argentina.

### Refuted

> Cristiano Ronaldo has won the FIFA World Cup.

### Mixed

> VAR has made football refereeing fairer.

### Insufficient Evidence

> The 2027 Cricket World Cup has already been fixed in favor of one team.

---

# Future Improvements

- Multi-language Support
- PDF Report Generation
- Additional Search Providers
- User Authentication
- Team Collaboration
- Advanced Analytics
- Explainable Confidence Scoring
- Distributed Agent Execution

---

# Team

Developed for **AIAgentathon 2026**

**Problem Statement:** AGX-06 – Fact-check and Debate Agents

---

# License

This project is licensed under the **MIT License**.

---

## Acknowledgements

VeritasAI is built using several open-source technologies.

- FastAPI
- LangGraph
- React
- TypeScript
- Tailwind CSS
- SQLAlchemy
- Google Gemini API
- Tavily Search API

We thank the open-source community for the tools and frameworks that made this project possible.
