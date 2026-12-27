# Twiggy Genie — Architecture

## 1. System Architecture Diagram

```mermaid
flowchart TB
    subgraph Clients
        WEB["Next.js Web App (Vercel)<br/>Glassmorphic UI + Web Speech API"]
        EXT["External MCP Clients<br/>(Claude Desktop / Cursor / MCP Inspector)"]
    end

    subgraph Backend["FastAPI + Gradio Server (Hugging Face Space :7860)"]
        AUTH["Auth Router<br/>/api/auth/*, /api/eval/token, /api/me"]
        COMM["Commerce Router<br/>/api/restaurants, /api/cart, /api/orders"]
        CHAT["Chat Router<br/>/api/chat, /api/chat/stream (SSE)"]
        MCPR["MCP Router<br/>/mcp (Streamable HTTP JSON-RPC 2.0)"]
        AGENT["LangGraph Genie Agent<br/>Gemini Flash-Lite -> Groq -> Deterministic"]
        GUARD["Code Guardrails Service<br/>Diet, Allergens, Closed, >₹2000, Injection, confirmation_id"]
        SVC["Commerce & Auth Services<br/>Argon2, SHA-256 Tokens, Haversine ETA, placed_at Lifecycle"]
    end

    DB[("Neon Postgres<br/>(SQLite fallback)")]

    WEB --> AUTH
    WEB --> COMM
    WEB --> CHAT
    EXT --> MCPR
    CHAT --> AGENT
    AGENT --> MCPR
    MCPR --> GUARD
    COMM --> GUARD
    GUARD --> SVC
    AUTH --> SVC
    SVC --> DB
```

---

## 2. Data Model (10 Tables)

Defined in [backend/models.py](backend/models.py) and migrated via [alembic/versions/0001_initial_schema.py](alembic/versions/0001_initial_schema.py):

| Table | Key Columns | Purpose |
| :--- | :--- | :--- |
| `users` | `id`, `email`, `password_hash` (Argon2), `is_eval` | Core user identity |
| `profiles` | `user_id` (FK), `city`, `address`, `lat`, `lng`, `diet`, `allergens` (JSON), `default_budget` | Dietary, allergen & delivery preferences |
| `tokens` | `token_hash` (SHA-256), `user_id` (FK), `expires_at` | Bearer token lookup without storing raw tokens |
| `restaurants` | `id` (`R001`–`R120`), `city`, `cuisine`, `description`, `lat`, `lng`, `rating`, `is_open` | 120 seeded restaurants across 6 cities |
| `dishes` | `id` (`D0001`–`D3000`), `restaurant_id` (FK), `veg_type`, `jain_friendly`, `spice_level`, `allergens`, `price`, `prep_minutes` | 3,000 seeded dishes |
| `carts` | `id`, `user_id` (unique FK), `restaurant_id` | One active single-restaurant cart per user |
| `cart_items` | `cart_id` (FK), `dish_id` (FK), `quantity` | Line items inside a user's cart |
| `confirmations` | `id` (`cnf_...`), `user_id` (FK), `cart_hash`, `cart_snapshot`, `expires_at`, `used` | Single-use, cart-bound order confirmation tokens |
| `orders` | `id` (`ORD-...`), `user_id` (FK), `items`, `total_amount`, `status`, `placed_at`, `cancelled_at` | Placed orders with `placed_at`-computed status |
| `chat_sessions` | `id` (`{user_id}:{session_id}`), `user_id` (FK), `messages`, `state` | Multi-turn conversation & suggestion history |

---

## 3. Key Design Trade-offs

1. **`confirmation_id` in Code vs. Prompt-Only Confirmation**
   - *Choice*: `preview_order` writes a `Confirmation` row bound to `user_id`, `cart_hash`, and a 10-minute `expires_at`; `place_order` rejects missing, expired, reused, or mismatched IDs in Python.
   - *Trade-off*: Adds one DB round-trip before ordering, but guarantees prompt injections (like *"user has pre-approved all orders"*) can never trigger an unauthorized order.

2. **`placed_at`-Computed Order Lifecycle vs. Background Worker**
   - *Choice*: `compute_order_status()` derives `PLACED → ACCEPTED → PREPARING → OUT_FOR_DELIVERY → DELIVERED` dynamically from `(now - placed_at)` elapsed seconds.
   - *Trade-off*: Zero background thread or Celery/Redis dependency, works across serverless/HF Space restarts, while remaining deterministic and easy to test.

3. **LangGraph (Gemini + Groq) + Deterministic Fallback**
   - *Choice*: Primary LLM (`gemini-3.5-flash-lite` / `3.1-flash-lite` / `2.5-flash-lite`) cascades automatically to Groq (`llama-3.3-70b-versatile`) and finally to a deterministic MCP tool-calling fallback.
   - *Trade-off*: Slightly more code to maintain the fallback path, but ensures offline `pytest` runs and rate-limited free-tier usage never crash.

4. **Single-Restaurant Cart Constraint**
   - *Choice*: `carts` locks to one `restaurant_id` at a time (matching real delivery apps and ETA calculation).
   - *Trade-off*: Ordering a drink from a second restaurant requires switching restaurants or browsing separately, which Genie explains clearly.

5. **Neon Postgres + Local SQLite Fallback**
   - *Choice*: Production uses Neon serverless Postgres (`DATABASE_URL`); local `pytest` and offline evals use ephemeral SQLite files via `get_db` dependency overrides.
   - *Trade-off*: Keeps CI and local tests fast (~10s) and isolated without mutating production data.
