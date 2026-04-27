"""Tests for the Gradio app module."""

from __future__ import annotations

import json

import httpx

from outpost import gradio_app


class _StreamResponse:
    def __init__(self, lines: list[str]):
        self._lines = lines

    def raise_for_status(self) -> None:
        return None

    def iter_lines(self):
        for line in self._lines:
            yield line

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False


class _ClientStub:
    def __init__(self, response: _StreamResponse):
        self.response = response
        self.calls = []

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False

    def stream(self, method: str, url: str, json: dict, headers: dict | None = None):
        self.calls.append({"method": method, "url": url, "json": json, "headers": headers or {}})
        return self.response


def test_build_messages_includes_prior_history():
    messages = gradio_app.build_messages(
        "How are you?",
        [
            {"role": "user", "content": "Hi"},
            {"role": "assistant", "content": "Hello"},
        ],
    )

    assert messages == [
        {"role": "user", "content": "Hi"},
        {"role": "assistant", "content": "Hello"},
        {"role": "user", "content": "How are you?"},
    ]


def test_stream_chat_accumulates_openai_stream_chunks(monkeypatch):
    first = {
        "choices": [{"delta": {"content": "Hello"}, "finish_reason": None}],
    }
    second = {
        "choices": [{"delta": {"content": " world"}, "finish_reason": None}],
    }
    final = {
        "choices": [{"delta": {}, "finish_reason": "stop"}],
    }
    response = _StreamResponse(
        [
            f"data: {json.dumps(first)}",
            f"data: {json.dumps(second)}",
            f"data: {json.dumps(final)}",
            "data: [DONE]",
        ]
    )
    client = _ClientStub(response)

    monkeypatch.setenv("HERMES_ENDPOINT", "http://127.0.0.1:8765/v1")
    monkeypatch.setenv("HERMES_API_KEY", "secret")
    monkeypatch.setattr(gradio_app.httpx, "Client", lambda timeout: client)

    chunks = list(gradio_app.stream_chat("Hi", []))

    assert chunks == ["Hello", "Hello world"]
    assert client.calls[0]["method"] == "POST"
    assert client.calls[0]["url"] == "http://127.0.0.1:8765/v1/chat/completions"
    assert client.calls[0]["json"]["stream"] is True
    assert client.calls[0]["headers"] == {"Authorization": "Bearer secret"}


def test_stream_chat_reports_connection_error(monkeypatch):
    class _BrokenClient:
        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc, tb):
            return False

        def stream(self, method: str, url: str, json: dict, headers: dict | None = None):
            raise httpx.ConnectError("boom")

    monkeypatch.setenv("HERMES_ENDPOINT", "http://127.0.0.1:9999/v1")
    monkeypatch.setattr(gradio_app.httpx, "Client", lambda timeout: _BrokenClient())

    chunks = list(gradio_app.stream_chat("Hi", []))

    assert chunks == ["Error: Could not connect to backend at http://127.0.0.1:9999/v1"]
