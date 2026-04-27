"""CLI for Outpost."""

from __future__ import annotations

import os

import click
import httpx
from dotenv import load_dotenv

from outpost.gradio_app import get_backend_headers

load_dotenv()


def check_backend(endpoint: str) -> None:
    """Fail fast when the configured backend is unreachable."""
    models_url = f"{endpoint.rstrip('/')}/models"
    try:
        response = httpx.get(models_url, timeout=5.0, headers=get_backend_headers())
        response.raise_for_status()
    except Exception as exc:  # pragma: no cover - exercised through CLI behavior
        raise click.ClickException(
            "Could not reach the configured backend at "
            f"{models_url}. Set HERMES_ENDPOINT to an OpenAI-compatible /v1 base URL "
            "and HERMES_API_KEY if the backend requires bearer auth."
        ) from exc


@click.group()
def cli() -> None:
    """Outpost - WebUI for multi-agent AI crews."""


@cli.command()
@click.option("--host", default="127.0.0.1", show_default=True, help="Host to bind to")
@click.option("--port", default=7860, show_default=True, help="Port to bind to")
@click.option(
    "--skip-backend-check",
    is_flag=True,
    help="Launch even if the configured backend health check fails",
)
def serve(host: str, port: int, skip_backend_check: bool) -> None:
    """Start the Gradio web UI."""
    from outpost.gradio_app import create_demo, get_hermes_endpoint

    endpoint = get_hermes_endpoint()
    if not skip_backend_check:
        check_backend(endpoint)

    auth = None
    username = os.getenv("OUTPOST_USERNAME")
    password = os.getenv("OUTPOST_PASSWORD")
    if username and password:
        auth = (username, password)

    demo = create_demo()
    demo.launch(server_name=host, server_port=port, auth=auth)


if __name__ == "__main__":
    cli()
