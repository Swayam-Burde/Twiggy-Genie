"""Hugging Face Gradio Space entrypoint hosting the FastAPI app on port 7860."""

import os

import gradio as gr
import uvicorn

from backend.main import app

with gr.Blocks(title="Twiggy Genie Backend") as demo:
    gr.Markdown("# Twiggy Genie Backend\nFastAPI + MCP Server is running. Check `/health` for status.")

# Mount Gradio under /gradio so FastAPI owns /, /health, /api/*, and /mcp
app = gr.mount_gradio_app(app, demo, path="/gradio")

if __name__ == "__main__":
    port = int(os.environ.get("PORT", "7860"))
    uvicorn.run(app, host="0.0.0.0", port=port)
