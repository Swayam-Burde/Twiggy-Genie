"""FastAPI application and router wiring for Twiggy Genie."""

from __future__ import annotations

from fastapi import APIRouter, FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.database import DATABASE_URL, Base, SessionLocal, engine
from backend.routers.auth_router import router as auth_router
from backend.routers.chat_router import router as chat_router
from backend.routers.commerce_router import router as commerce_router
from backend.routers.mcp_router import router as mcp_router
from backend.seed import seed_database

router = APIRouter()


@router.get("/health")
def health() -> dict[str, str]:
    """Health check endpoint for Hugging Face Space and uptime monitors."""
    db_kind = "sqlite" if DATABASE_URL.startswith("sqlite") else "postgres"
    return {"status": "ok", "service": "twiggy-genie", "db": db_kind}


router.include_router(auth_router)
router.include_router(commerce_router)
router.include_router(mcp_router)
router.include_router(chat_router)


def init_app_data() -> None:
    """Ensure tables and seed data exist on startup."""
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        seed_database(db)


app = FastAPI(
    title="Twiggy Genie API",
    version="0.2.0",
    description="Twiggy Commerce API, MCP Server, and Genie Agent",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(router)
