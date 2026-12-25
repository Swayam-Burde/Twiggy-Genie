"""Hugging Face Space entrypoint hosting FastAPI + mounted Gradio status page."""

import gradio as gr

from backend.main import app

with gr.Blocks(title="Twiggy Genie Backend") as demo:
    gr.Markdown("# Twiggy Genie Backend\nFastAPI + MCP Server is running. Check `/health` for status.")

# Mount Gradio under /gradio so FastAPI owns /, /health, /api/*, and /mcp
app = gr.mount_gradio_app(app, demo, path="/gradio")
