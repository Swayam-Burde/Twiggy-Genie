"""Hugging Face Gradio Space entrypoint hosting FastAPI routes via gradio.Server."""

from fastapi.middleware.cors import CORSMiddleware
from gradio import Server

from backend.main import router

app = Server(title="Twiggy Genie Backend")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(router)

if __name__ == "__main__":
    app.launch()
