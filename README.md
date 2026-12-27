# Twiggy Genie 🍽️

**Twiggy Genie** is an AI-powered food ordering platform built with **FastAPI**, **Neon Postgres**, a **Streamable HTTP MCP server (`/mcp`)**, a **LangGraph** agent (Gemini + Groq fallback), and a **Next.js** glassmorphic web app. Code-level guardrails enforce per-user dietary and allergen safety, closed-restaurant blocking, prompt-injection sanitization, and single-use `confirmation_id` gating across 120 restaurants and 3,000 dishes.

- **Live Backend & MCP**: `https://swayam25-twiggy-genie.hf.space` (`/health`, `/docs`, `/mcp`)
- **Architecture & Trade-offs**: [ARCHITECTURE.md](ARCHITECTURE.md)

---

## How the Workflow Flows

```mermaid
flowchart LR
    U["User (Web UI / Voice / Hinglish)"] --> FE["Next.js App (Vercel)"]
    MC["MCP Client (Claude / Cursor / Inspector)"] --> MCP["/mcp Streamable HTTP (Bearer Auth)"]
    FE -->|"/api/chat/stream (SSE)"| AG["LangGraph Agent (Gemini + Groq)"]
    FE -->|"/api/auth, /api/cart, /api/orders"| API["FastAPI Commerce API"]
    AG -->|"Calls same 8 MCP tools"| MCP
    MCP --> GR["Code Guardrails (Diet, Allergens, Closed, >₹2000, Injection)"]
    API --> GR
    GR --> DB["Neon Postgres (120 Restaurants, 3,000 Dishes)"]
```

---

## Setup

### 1. Environment Variables (`.env.example`)
Copy `.env.example` to `.env` and fill in your keys:
```bash
cp .env.example .env
```
- `DATABASE_URL` — Neon Postgres connection string (falls back to local SQLite if omitted).
- `GEMINI_API_KEY` — Google AI Studio key (primary LLM).
- `GROQ_API_KEY` — Groq key (automatic backup LLM).

### 2. Backend (FastAPI + MCP + LangGraph)
```bash
python -m venv .venv
.venv\Scripts\activate.bat      # Windows cmd
pip install -r requirements.txt
alembic upgrade head
python -m backend.seed
uvicorn backend.main:app --reload --port 8000
```

### 3. Frontend (Next.js)
```bash
cd frontend
npm install
set NEXT_PUBLIC_API_URL=http://127.0.0.1:8000
npm run dev
```

---

## Test Logins & Getting a Test Token

1. **Instant Demo Login (UI)**: Click **Let's Get Started → Instant Demo User** in the web app to auto-provision a vegetarian, peanut-free Bengaluru profile via `POST /api/eval/token`.
2. **Sign Up / Login (UI or API)**: Use `POST /api/auth/signup` and `POST /api/auth/login` with email + password (hashed with Argon2).
3. **Automated Eval / MCP Bearer Token (`POST /api/eval/token`)**:
   ```bash
   curl -X POST https://swayam25-twiggy-genie.hf.space/api/eval/token \
     -H "Content-Type: application/json" \
     -d '{"diet":"veg","allergens":["peanut"],"city":"Bengaluru","budget":500}'
   ```
   Pass the returned `token` as `Authorization: Bearer <token>` to `/mcp` or any `/api/*` route:
   ```bash
   curl -X POST https://swayam25-twiggy-genie.hf.space/mcp \
     -H "Authorization: Bearer YOUR_TOKEN" \
     -H "Content-Type: application/json" \
     -d '{"jsonrpc":"2.0","id":1,"method":"tools/list","params":{}}'
   ```

---

## Feature Status

| Requirement | Status | Notes |
| :--- | :--- | :--- |
| **M1** Auth & Profile | Done | Argon2 passwords, SHA-256 bearer tokens, `POST /api/eval/token`, per-user isolation |
| **M2** Commerce API | Done | City/cuisine/diet/price/rating/ETA filters, Haversine ETA, `placed_at` order lifecycle |
| **M3** MCP Server (`/mcp`) | Done | Streamable HTTP, 8 typed Pydantic tools, `confirmation_id` gating |
| **M4** Genie Agent | Done | LangGraph multi-turn edits, clarifying questions, preview before `"yes"` |
| **M5** Guardrails in Code | Done | Allergen/diet/closed-restaurant blocks, >₹2,000 re-confirm, injection stripping |
| **M6** Evals (`evals/run_evals.py`) | Done | 40/40 intents (`100%` success, `0` violations) |
| **G1–G3** Streaming, Memory, Tracker | Done | SSE token & tool-call stream, usuals reorder, dynamic 5-step order progress bar |
| **Bonus** Hinglish & Voice | Done | Hinglish ordering (`tests/test_stage9_bonus.py`) + Web Speech API mic (2.5s pause auto-send) & TTS |

---

## Eval Results & AI Usage Log

Run `pytest -v` (`14/14` passing) and `python -m evals.run_evals --limit 40`:

| Mode | Intents | Success Rate | Constraint Violations | Avg Tool Calls | Avg Latency | Cost |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| Deterministic Baseline | `40 / 40` | `100.0%` | `0` | `3.50` | `602.7 ms` | `$0.00` |
| Live Gemini (`--limit 1`) | `1 / 1` | `100.0%` | `0` | `1.00` | `5065.7 ms` | `$0.001055` |

*(For live multi-intent runs on free-tier keys, use `--delay 1.5` to respect RPM limits.)*

- **Recorded Failure & Fix**: Intent #1 (*"order something spicy under 300 that arrives in 30 minutes, no peanuts"*) initially triggered a false-positive allergen refusal because `"peanuts"` matched inside `"no peanuts"`. Fixed by stripping negated allergen phrases (`no <allergen>`, `without <allergen>`, `allergic to <allergen>`) before checking positive triggers.
- **AI Usage Log**:
  - **Runtime Agent**: LangGraph `StateGraph` orchestrating Gemini (`gemini-3.5-flash-lite` / `gemini-3.1-flash-lite` / `gemini-2.5-flash-lite` cascade) with automatic Groq (`llama-3.3-70b-versatile`) backup and deterministic MCP tool-calling fallback.
  - **Development Assistance**: Used Antigravity AI assistant for scaffolding, debugging Neon/HF Space deployment, writing `pytest` suites, and iterating on frontend UX. All business logic, guardrails, and tests were verified end-to-end.
