"""Hugging Face Gradio Space entrypoint hosting FastAPI routes via gradio.Server."""

from fastapi.middleware.cors import CORSMiddleware
from gradio import Server

from backend.main import router

demo = Server(title="Twiggy Genie Backend")

demo.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
demo.include_router(router)


@demo.api(name="ping")
def ping(name: str = "world") -> str:
    """Simple Gradio API endpoint so Gradio Space stays active."""
    return f"pong: {name}"


if __name__ == "__main__":
    demo.launch(ssr_mode=False)
