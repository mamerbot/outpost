"""CLI for Outpost."""

import click


@click.group()
def cli() -> None:
    """Outpost - WebUI for multi-agent AI crews."""
    pass


@cli.command()
@click.option("--host", default="0.0.0.0", help="Host to bind to")
@click.option("--port", default=7860, help="Port to bind to")
def serve(host: str, port: int) -> None:
    """Start the Gradio web UI."""
    from outpost.gradio_app import demo

    demo.launch(server_name=host, server_port=port)


if __name__ == "__main__":
    cli()
