"""Gradio WebUI for Outpost."""

from __future__ import annotations

import json
import os
from typing import Iterable

import gradio as gr
import httpx
from dotenv import load_dotenv

load_dotenv()

DEFAULT_HERMES_ENDPOINT = "http://127.0.0.1:8642/v1"
DEFAULT_MODEL = "gpt-5.4-medium"


def get_backend_headers() -> dict[str, str]:
    """Return auth headers for the configured backend, if any."""
    api_key = os.getenv("HERMES_API_KEY", "").strip()
    if not api_key:
        return {}
    return {"Authorization": f"Bearer {api_key}"}


def get_hermes_endpoint() -> str:
    """Return the configured OpenAI-compatible backend endpoint."""
    return os.getenv("HERMES_ENDPOINT", DEFAULT_HERMES_ENDPOINT).rstrip("/")


def get_model_name() -> str:
    """Return the configured model name."""
    return os.getenv("OUTPOST_MODEL", DEFAULT_MODEL)


def build_messages(message: str, history: list[dict]) -> list[dict[str, str]]:
    """Translate Gradio chat history into OpenAI-style messages."""
    messages: list[dict[str, str]] = []
    for item in history or []:
        if isinstance(item, dict):
            role = item.get("role")
            content = item.get("content")
            if role in {"user", "assistant", "system"} and isinstance(content, str):
                messages.append({"role": role, "content": content})
        elif isinstance(item, (list, tuple)) and len(item) == 2:
            user_text, assistant_text = item
            if user_text:
                messages.append({"role": "user", "content": str(user_text)})
            if assistant_text:
                messages.append({"role": "assistant", "content": str(assistant_text)})
    messages.append({"role": "user", "content": message})
    return messages


def iter_openai_stream(response: httpx.Response) -> Iterable[str]:
    """Parse OpenAI-compatible SSE stream chunks into accumulated text."""
    content = ""
    for line in response.iter_lines():
        if not line or not line.startswith("data: "):
            continue
        payload = line[6:].strip()
        if payload == "[DONE]":
            break
        try:
            chunk = json.loads(payload)
        except json.JSONDecodeError:
            continue
        choices = chunk.get("choices") or []
        if not choices:
            continue
        delta = choices[0].get("delta") or {}
        piece = delta.get("content")
        if piece:
            content += piece
            yield content


def stream_chat(message: str, history: list[dict]) -> Iterable[str]:
    """Stream chat responses from an OpenAI-compatible backend."""
    endpoint = get_hermes_endpoint()
    payload = {
        "model": get_model_name(),
        "messages": build_messages(message, history),
        "stream": True,
    }
    try:
        headers = get_backend_headers()
        with httpx.Client(timeout=60.0) as client:
            with client.stream(
                "POST",
                f"{endpoint}/chat/completions",
                json=payload,
                headers=headers,
            ) as response:
                response.raise_for_status()
                yielded = False
                for chunk in iter_openai_stream(response):
                    yielded = True
                    yield chunk
                if not yielded:
                    yield "Error: Backend returned no streamed content"
    except httpx.ConnectError:
        yield f"Error: Could not connect to backend at {endpoint}"
    except httpx.HTTPStatusError as exc:
        details = exc.response.text.strip() if exc.response is not None else str(exc)
        yield f"Error: Backend returned HTTP {exc.response.status_code}: {details}"
    except Exception as exc:
        yield f"Error: {exc}"


def create_demo() -> gr.ChatInterface:
    """Create the Gradio demo app."""
    return gr.ChatInterface(
        fn=stream_chat,
        title="Outpost",
        description=(
            "WebUI for multi-agent AI crews — command center for Hermes Agent-compatible backends"
        ),
    )


demo = create_demo()
