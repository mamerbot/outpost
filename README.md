# Outpost — WebUI for Multi-Agent AI Crews

**A command center for Hermes Agent — accessible from anywhere.**

WebUI for multi-agent AI crews. Built for solo devs and small teams who want the power of agent orchestration without the ops overhead.

## Features

- **Multi-agent orchestration** — manage crews, not just single chat sessions
- **Real-time streaming** — tokens appear as they generate, no flicker
- **Self-hosted** — your server, your API keys, your rules
- **Remote access** — zero-config exposure via Tailscale Funnel
- **Sandboxed execution** — agents run with minimal privileges
- **Team-ready** — shared workspaces and collaboration (roadmap)

## Architecture

```
[Browser]
    | HTTPS
    v
[Tailscale Funnel] ← Your server (localhost only otherwise)
    |
    v
[Outpost WebUI] → [Hermes Agent] → [LLM: Ollama / OpenAI / Anthropic / etc.]
```

## Quick Start

### Prerequisites

- Python 3.11+
- [Hermes Agent](https://github.com/mamercad/hermes) running with a streaming endpoint
- [Tailscale](https://tailscale.com/) installed and authenticated

### 1. Clone and install

```bash
git clone https://github.com/mamercad/outpost.git
cd outpost
pip install -e .
```

### 2. Configure

```bash
cp .env.example .env
# Edit .env — HERMES_ENDPOINT must point at an OpenAI-compatible /v1 backend
# Example Hermes API server: http://127.0.0.1:8642/v1
# Example cursor-cosplay:    http://127.0.0.1:8765/v1
# If the backend requires bearer auth, set HERMES_API_KEY too
# Optional: set OUTPOST_USERNAME / OUTPOST_PASSWORD for basic auth
```

### 3. Run locally

```bash
uv run outpost serve --host 127.0.0.1 --port 7860
# Open http://127.0.0.1:7860
```

### 4. Expose privately over Tailscale

```bash
tailscale serve 7860
tailscale serve status
# Open the ts.net URL from another device on your tailnet
```

### Tailscale Funnel Setup

#### One-Time Setup

```bash
# Ensure Tailscale is authenticated and running
tailscale up

# Enable Funnel on port 8080 (binds 0.0.0.0:8080, terminates TLS)
tailscale funnel 8080

# Verify
tailscale funnel status
# Output: Ports: 8080: on https://your-hostname.ts.net

# Funnel persists across reboots — only run once per port
```

#### ACL Guidance

Funnel allows any authenticated tailnet member to reach your Outpost. Restrict with ACLs.

**In your Tailscale admin console:**

```json
{
  "acls": [
    {
      "action": "accept",
      "src": ["group:outpost-users"],
      "dst": ["your-hostname:8080"],
    }
  ]
}
```

Replace `your-hostname` with your machine's Tailscale hostname (shown in `tailscale status`).

To find your hostname:

```bash
tailscale status --self --json | jq -r '.Self.DNSName'
```

#### Auto-Start on Reboot

Both tailscaled and Outpost need to start on boot.

**1. Enable tailscaled as a system service:**

```bash
sudo systemctl enable --now tailscaled
```

**2. Enable Outpost as a user service:**

Create `~/.config/systemd/user/outpost.service`:

```ini
[Unit]
Description=Outpost WebUI
After=network-online.target tailscaled.service
Wants=network-online.target

[Service]
Type=simple
ExecStart=/home/user/.local/bin/outpost serve --port 8080
WorkingDirectory=/home/user/outpost
Environment="HERMES_ENDPOINT=http://localhost:8000"
Restart=on-failure
RestartSec=5

[Install]
WantedBy=default.target
```

```bash
systemctl --user daemon-reload
systemctl --user enable --now outpost
```

**3. Verify:**

```bash
systemctl --user status outpost
tailscale funnel status
```

#### Tailscale Gotchas

- **Use `tailscale serve` for private testing** — it stays on your tailnet
- **Use `tailscale funnel` only when you intentionally want public internet exposure**
- **Hostname changes break TLS/public URLs** — if your Tailscale hostname changes, re-run the relevant serve/funnel command
- **Keep Outpost bound to localhost** — let Tailscale be the only ingress
- **Enable app auth before sharing** — set `OUTPOST_USERNAME` and `OUTPOST_PASSWORD`

## Security

**Read this before exposing to the internet.**

For personal testing, prefer:

1. `tailscale serve` instead of Funnel
2. `OUTPOST_USERNAME` / `OUTPOST_PASSWORD` enabled
3. localhost binding (`--host 127.0.0.1`)

The agent process has your server's permissions. An unauthenticated, unsandboxed agent exposed to the internet is a catastrophe. See [SECURITY.md](SECURITY.md) for full guidance.

## Project Status

| Phase | Status | Description |
|-------|--------|-------------|
| Phase 1: Gradio MVP | ✅ Planning | Gradio + Funnel — fastest path to working UI |
| Phase 2: FastAPI + HTMX | 🔲 Planned | Production-grade WebUI with full control |
| Phase 3: Team features | 🔲 Planned | Shared workspaces, permissions, collaboration |

## Tech Stack

- **Web framework:** Gradio (Phase 1) → FastAPI + HTMX (Phase 2)
- **Agent backend:** Hermes Agent (CLI AI agent framework)
- **Exposure:** Tailscale Funnel (zero-config HTTPS)
- **Sandboxing:** bubblewrap / firejail
- **License:** MIT

## License

MIT License. Copyright (c) 2026 Emtesseract.

---

Made with :heart: and :coffee: in Michigan. Copyright (2026) Emtesseract
