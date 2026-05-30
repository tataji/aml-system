# AML Investigation System
### Multi-Agent Anti-Money Laundering Platform

A production-ready system using **9 specialized Claude AI agents** to investigate financial crime cases in real time. Built with FastAPI + React, streaming results via SSE.

---

## Architecture

```
Frontend (React/Vite)
    │  SSE stream / REST
    ▼
FastAPI Backend
    │
    ▼
Orchestrator Agent
    │  parallel dispatch
    ├── Transaction Analyst   — structuring, round-tripping, velocity
    ├── Entity Resolver       — KYC, shell companies, ownership chains
    ├── Network Mapper        — account graph, link analysis
    ├── KYC/CDD Agent         — OFAC/UN sanctions, PEP screening
    ├── Geo-Risk Agent        — FATF grey/blacklist, jurisdiction risk
    ├── Behaviour Analyst     — smurfing, threshold avoidance
    ├── Typology Matcher      — FATF typology matching
    ├── Narrative Writer      — SAR narrative generation
    └── Orchestrator          — risk score synthesis + SAR decision
```

## Quick start

### Prerequisites
- Python 3.12+
- Node.js 20+
- Anthropic API key

### Backend

```bash
cd backend
python -m venv venv && source venv/bin/activate   # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
# Add your ANTHROPIC_API_KEY to .env
uvicorn main:app --reload
# → http://localhost:8000
# → http://localhost:8000/docs  (Swagger UI)
```

### Frontend

```bash
cd frontend
npm install
npm run dev
# → http://localhost:5173
```

### Docker (full stack)

```bash
cp backend/.env.example .env
# Add ANTHROPIC_API_KEY to .env
docker-compose up --build
# → http://localhost:3000
```

---

## API reference

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET    | `/api/cases/` | List all cases (filterable) |
| POST   | `/api/cases/` | Create new case |
| GET    | `/api/cases/{id}` | Get case details |
| GET    | `/api/cases/{id}/transactions` | Case transactions |
| POST   | `/api/investigations/` | Run full investigation (blocking) |
| GET    | `/api/investigations/stream/{case_id}` | **SSE stream** — real-time agent updates |
| GET    | `/api/investigations/{id}` | Get investigation results |
| GET    | `/api/reports/{id}/sar-narrative` | Download SAR narrative |
| GET    | `/api/agents/` | List agent definitions |

### SSE Stream events

Connect: `const es = new EventSource('/api/investigations/stream/AML-2024-0847')`

| Event | Payload |
|-------|---------|
| `start` | `{ investigation_id, case_id }` |
| `agent_start` | `{ agent_id, agent_name }` |
| `agent_done` | `{ agent_id, summary, risk_contribution, elapsed_ms }` |
| `finding` | `{ severity, title, detail, agent_id, indicators[] }` |
| `complete` | `{ risk_score, sar_recommended, escalation_level, sar_narrative, ... }` |

---

## Investigation phases

**Phase 1 — Parallel (6 agents simultaneously)**
Transaction Analyst · Entity Resolver · Network Mapper · KYC/CDD · Geo-Risk · Behaviour Analyst

**Phase 2 — Typology matching** (uses phase 1 summaries as context)

**Phase 3 — SAR narrative** (uses all findings)

**Phase 4 — Orchestrator synthesis** (final risk score + SAR decision)

---

## Extending the system

**Add a new agent:**
1. Add entry to `AGENTS` dict in `backend/agents/orchestrator.py`
2. Add it to the `phase1_agents` list or create a new phase
3. Map `agent_id` → display info in `frontend/src/pages/InvestigationPage.tsx`

**Switch to Postgres:**
Replace `aiosqlite` with `asyncpg` + `databases` and update `DATABASE_URL` in `.env`.

**Add auth:**
Add `python-jose` + `passlib` to requirements and a `deps/auth.py` middleware.

---

## Demo cases (pre-seeded)

| Case ID | Subject | Pattern | Risk |
|---------|---------|---------|------|
| AML-2024-0847 | Priya Mehta | Layering + Structuring | Critical |
| AML-2024-0712 | TechTrade Pvt Ltd | Trade-Based ML | High |
| AML-2024-0659 | Rajan Exports | Velocity anomaly | Medium (clears) |
| AML-2024-0601 | Arjun Sharma | Terrorist financing | High |
| AML-2024-0588 | GlobalFX Pvt Ltd | Hawala network | Medium |

---

## Tech stack

| Layer | Technology |
|-------|-----------|
| AI agents | Anthropic Claude claude-sonnet-4-20250514 |
| Backend | FastAPI + uvicorn |
| Database | SQLite (aiosqlite) → swap to Postgres |
| Streaming | Server-Sent Events (SSE) |
| Frontend | React 18 + TypeScript + Vite |
| Styling | Tailwind CSS |
| Charts | Recharts |
| Deployment | Docker + nginx |
