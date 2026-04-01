"""Gradio WebUI for Outpost."""

import os

import gradio as gr
import httpx

HERMES_ENDPOINT = os.getenv("HERMES_ENDPOINT", "http://localhost:8000")


def stream_chat(message: str, history: list[dict]) -> str:
    """Stream chat responses from Hermes endpoint."""
    try:
        with httpx.Client(timeout=60.0) as client:
            response = client.post(
                f"{HERMES_ENDPOINT}/chat",
                json={"message": message, "history": history},
                stream=True,
            )
            response.raise_for_status()
            for chunk in response.iter_text():
                if chunk:
                    yield chunk
    except httpx.ConnectError:
        yield f"Error: Could not connect to Hermes at {HERMES_ENDPOINT}"
    except Exception as e:
        yield f"Error: {e}"


demo = gr.ChatInterface(
    fn=stream_chat,
    title="Outpost",
    description="WebUI for multi-agent AI crews — command center for Hermes Agent",
)
