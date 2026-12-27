---
title: Twiggy Genie
emoji: 🏃
colorFrom: blue
colorTo: green
sdk: gradio
sdk_version: 6.34.0
python_version: '3.12'
app_file: app.py
pinned: false
---

# Twiggy Genie 🍽️

An AI-powered, guardrail-enforced food ordering platform built with **FastAPI**, **Neon Postgres**, **Streamable HTTP MCP**, **LangGraph** (Gemini + Groq), and **Next.js**.

- **Live Backend + MCP**: `https://swayam25-twiggy-genie.hf.space` (`/health`, `/docs`, `/mcp`)
- **Architecture Details**: See [ARCHITECTURE.md](ARCHITECTURE.md)

---

## Features
- **Auth & Profiles**: Argon2 password hashing, SHA-256 hashed Bearer tokens, dietary (`veg`, `jain`, `eggetarian`, `nonveg`) & allergen profiles, and `POST /api/eval/token`.
- **Commerce API**: 120 restaurants (`R001`–`R120`) and 3,000 dishes (`D0001`–`D3000`), Haversine ETA (`prep_minutes + travel_time`), closed-restaurant enforcement, and `placed_at`-computed order lifecycle (`PLACED → ACCEPTED → PREPARING → OUT_FOR_DELIVERY → DELIVERED`).
- **Streamable HTTP MCP (`/mcp`)**: Typed Pydantic input/output schemas for `search_restaurants`, `get_menu`, `add_to_cart`, `view_cart`, `preview_order`, `place_order`, `track_order`, and `cancel_order`.
- **Code-Level Guardrails**: Allergen & diet enforcement on add/preview/place, cart-bound single-use `confirmation_id`, extra confirmation above ₹2,000, and prompt-injection stripping.
- **Genie Agent & Web App**: Streaming SSE chat with visible tool-call traces, multi-turn edits, live cart & order tracker, Hinglish support, and Web Speech API voice input/output.

---

## Local Setup

### 1. Backend
```bash
python -m venv .venv
.venv\Scripts\activate.bat   # Windows cmd
pip install -r requirements.txt
```
Create `.env`:
```env
DATABASE_URL=postgresql://...   # Neon Postgres (optional; falls back to SQLite locally)
GEMINI_API_KEY=...
GROQ_API_KEY=...
```
Seed & run:
```bash
python -m backend.seed
uvicorn backend.main:app --reload --port 8000
```

### 2. Frontend (`frontend/`)
```bash
cd frontend
npm install
set NEXT_PUBLIC_API_URL=http://127.0.0.1:8000
npm run dev
```

---

## Getting a Test Token & Using `/mcp`

Issue a fresh per-user Bearer token via `POST /api/eval/token`:
```bash
curl -X POST https://swayam25-twiggy-genie.hf.space/api/eval/token \
  -H "Content-Type: application/json" \
  -d '{"diet":"veg","allergens":["peanut"],"city":"Bengaluru","budget":500}'
```

Call `/mcp` with `Authorization: Bearer <token>`:
```bash
curl -X POST https://swayam25-twiggy-genie.hf.space/mcp \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"jsonrpc":"2.0","id":1,"method":"tools/list","params":{}}'
```

---

## Tests & Evaluations

Run all unit & integration tests:
```bash
pytest -v
```

Run the end-to-end eval suite across all 40 intents (`twiggy_genie_v1/intents.json`):
```bash
python -m evals.run_evals --limit 40
```

### Latest Eval Summary (40/40 intents, deterministic baseline)
| Metric | Value |
| :--- | :--- |
| Intents Evaluated | `40 / 40` |
| Task Success Rate | `100.0%` |
| Constraint Violations | `0` |
| Average Tool Calls | `3.50` |
| Average Latency | `602.7 ms` (`p95: 618.6 ms`) |

*(Live Gemini single-intent check: `1/1 passed`, `0` violations, `5065.7 ms`, `$0.001055`. Use `--delay 1.5` when running multi-intent live LLM evals on free-tier keys.)*

### Recorded Eval Failure & Fix
- **Failure**: Intent #1 (*"order something spicy under 300 that arrives in 30 minutes, no peanuts"*) triggered a false-positive allergen refusal because `"peanuts"` matched inside `"no peanuts"`.
- **Fix**: Stripped negated allergen phrases (`no <allergen>`, `without <allergen>`, `allergic to <allergen>`) in `backend/agent/genie.py` before checking positive allergen triggers.
