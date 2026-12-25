"""Stage 0 FastAPI application and router for Twiggy Genie."""

from fastapi import APIRouter, FastAPI
from fastapi.middleware.cors import CORSMiddleware

router = APIRouter()


@router.get("/health")
def health() -> dict[str, str]:
    """Health check endpoint for Hugging Face Space and uptime monitors."""
    return {"status": "ok", "service": "twiggy-genie"}


app = FastAPI(
    title="Twiggy Genie API",
    version="0.1.0",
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
