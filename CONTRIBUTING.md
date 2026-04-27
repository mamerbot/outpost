# Contributing to Outpost

Thank you for your interest in contributing to Outpost!

## Getting Started

### Prerequisites

- Python 3.11+
- [uv](https://github.com/astral-sh/uv) (fast Python package manager)
- [Hermes Agent](https://github.com/mamercad/hermes) (for running the full stack)
- [Tailscale](https://tailscale.com/) (for remote access)

### Setup

```bash
git clone https://github.com/mamercad/outpost.git
cd outpost
make install
```

### Development Workflow

```bash
make lint       # Check for lint errors
make format     # Auto-format code
make test       # Run tests
make run        # Start the web UI
```

Or interactively:

```bash
uv run ruff check src/ tests/
uv run ruff format src/ tests/
uv run pytest tests/ -v
uv run outpost serve --port 7860
```

## Code Style

- We use **ruff** for linting and formatting
- Line length: 100 characters
- Target Python 3.11+
- Type hints are encouraged but not strictly enforced for new code
- Docstrings on public functions/classes

## Testing

Write tests for all new functionality. Run the full test suite with:

```bash
make test
```

For coverage:

```bash
make test-cov
```

## Project Structure

```
src/outpost/       # Source code
  gradio_app.py   # Gradio web UI
  cli.py          # CLI entrypoint
  auth.py         # Tailscale auth middleware
  rate_limit.py   # Rate limiting
  sandbox.py      # Bubblewrap sandboxing

tests/             # pytest test suite
.github/workflows/ # CI/CD pipelines
```

## Submitting Changes

1. Fork the repo and create a branch from `main`
2. Run `make lint` and `make test` — both must pass
3. Commit with a clear, conventional commit-style message
4. Open a PR against `main`

## Commit Style

Use conventional commits:

```
feat: add new feature
fix: fix a bug
docs: update documentation
test: add tests
refactor: restructure code
chore: tooling, CI, deps
```

## License

By contributing, you agree that your contributions will be licensed under the MIT License.
