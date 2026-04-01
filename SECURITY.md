# Security — Outpost

**Expose responsibly.** Outpost is a web UI for AI agents. An exposed, unauthenticated agent is a critical vulnerability.

## Threat Model

Outpost exposes a Gradio web UI via Tailscale Funnel. The attack surface includes:

- **The web UI** — Gradio handles SSR; assume all input is untrusted
- **The agent backend** — Hermes Agent executes with your server's permissions
- **API keys** — stored in environment variables on the host
- **File system** — agent may have read/write access per its launch environment
- **Network** — exposed port reaches any authenticated tailnet member

## Tailscale Funnel Exposure

`tailscale funnel 8080` binds port 8080 to all interfaces and terminates TLS at the Tailscale edge. Your Gradio app receives plain HTTP on localhost.

### What Funnel Does

```
[Client] --HTTPS--> [Tailscale Edge] --HTTP--> [Outpost:8080]
```

- Funnel handles certificates automatically (letsencrypt, *.ts.net)
- Funnel passes `X-Forwarded-For`, `X-Forwarded-Proto` headers
- Funnel does **not** authenticate requests — ACLs control reachability, not auth

### What Funnel Does NOT Do

- **Authentication** — any authenticated tailnet member can reach the service
- **Authorization** — Tailscale identity ≠ app-level permission
- **Rate limiting** — Gradio has no built-in rate limiting in Phase 1
- **Input sanitization** — Gradio passes user input directly to the agent

## ACL Guidance

Tailscale ACLs control **who can reach your Funnel port**. Write restrictive policies.

### Minimum Viable ACL

```json
{
  "acls": [
    {
      "action": "accept",
      "src": ["group:outpost-users"],
      "dst": ["outpost-host:8080"],
    }
  ],
  "grants": [
    {"src": ["group:outpost-users"], "dst": ["outpost-host"]},
  ]
}
```

Replace `outpost-host` with your machine's Tailscale hostname.

### More Restrictive: Individual Users

```json
{
  "acls": [
    {
      "action": "accept",
      "src": ["user:alice@example.com", "user:bob@example.com"],
      "dst": ["outpost-host:8080"],
    }
  ]
}
```

### Default Deny

```json
{
  "acls": [
    {"action": "accept", "src": ["*"], "dst": ["outpost-host:8080"]}
  ]
}
```

> **Warning:** `*` src in an ACL allows any authenticated tailnet member. Use group or user restrictions in production.

## Authentication

Tailscale identity is **not sufficient** for production. The service should verify callers.

###短期: Tailscale Auth (Development Only)

Funnel + tailnet authentication prevents random internet access but does not log who accessed the service.

### 长期: Application-Level Auth

Options for Phase 2+:

1. **HTTP Basic Auth** — proxy through a middleware that validates credentials
2. **Session tokens** — implement login in Gradio
3. **Tailscale API** — verify the caller's Tailscale identity via `/api/status` from the Gradio server

## Sandboxing

The agent process runs with the permissions of the user that launched Outpost. Sandbox it.

### bubblewrap (Recommended)

```bash
#!/bin/bash
bwrap \
  --dev /dev \
  --proc /proc \
  --hostname outpost \
  --cap-all drop \
  --uid 1000 \
  --gid 1000 \
  --bind /home/user/outpost /home/user/outpost \
  --bind /tmp /tmp \
  --ro-bind /etc/resolv.conf /etc/resolv.conf \
  -- python -m outpost serve --port 8080
```

### firejail Alternative

```bash
firejail --net=none --private=/home/user/outpost --private-tmp python -m outpost serve --port 8080
```

### What to Restrict

- **Network** — agent likely doesn't need outbound internet (it calls local LLM endpoints)
- **File system** — restrict to working directory only
- **Capabilities** — drop `CAP_SYS_ADMIN`, `CAP_NET_ADMIN`
- **Privileged ports** — never run as root

## Auto-Start on Reboot

Outpost should restart automatically after host reboots.

### systemd User Service (Recommended)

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

# Wait for Funnel to be ready
ExecStartPre=/bin/sleep 5

[Install]
WantedBy=default.target
```

Enable with:

```bash
systemctl --user daemon-reload
systemctl --user enable --now outpost
```

### Funnel Auto-Start

Funnel persists across reboots if `tailscaled` runs as a system service:

```bash
sudo systemctl enable --now tailscaled
tailscale funnel 8080   # One-time setup; persists in state
tailscale funnel status  # Verify
```

### Verify Both Start on Boot

```bash
# Check Outpost service
systemctl --user status outpost

# Check Funnel is serving
tailscale funnel status
```

## Gotchas

### 1. Funnel Binds All Interfaces

`tailscale funnel 8080` listens on `0.0.0.0:8080`. If your firewall allows inbound, anyone can reach it (subject to ACLs). Test with:

```bash
ss -tlnp | grep 8080
curl -v http://localhost:8080   # Local test
curl -v https://your-host.ts.net  # Remote test from tailnet
```

### 2. ACL Changes Are Immediate

Tailscale ACLs apply within seconds. There is no grace period. Test changes in a staging tailnet before production.

### 3. Funnel + HTTPS Only

Funnel only serves HTTPS. HTTP requests to the public URL return 301 redirects. Local HTTP (`http://localhost:8080`) works fine for development.

### 4. Gradio WebSocket Streaming

Gradio uses WebSockets for streaming. Funnel forwards them transparently. If streaming fails, check:

```bash
# Verify WebSocket upgrade works
wscat -c wss://your-host.ts.net/queue/join
```

### 5. Hostname Changes Break Funnel

If your Tailscale hostname changes, the *.ts.net certificate becomes invalid. Re-run:

```bash
tailscale funnel 8080
```

### 6. Certificate Renewal

Tailscale handles Let's Encrypt certificates automatically. Renewal happens every 60 days. No action needed if Funnel stays running.

### 7. Multiple Ports

You can only Funnel one port per host (or use `--bg` for multiple):

```bash
tailscale funnel 8080 --bg   # Serve 8080 in background
tailscale funnel 443         # Error: port already funneled
```

### 8. Exit Node + Funnel

Using an exit node + Funnel together may cause routing loops. Test carefully.

## Incident Response

If you suspect unauthorized access:

1. **Kill Funnel immediately:** `tailscale funnel 8080 --reset`
2. **Audit access logs:** `tailscale serve status`
3. **Review ACLs:** Check for overly permissive rules
4. **Rotate API keys:** Any keys visible to the agent may be compromised
5. **Check agent activity:** Review Hermes Agent logs for unauthorized commands

## Links

- [Tailscale Funnel Docs](https://tailscale.com/funnel)
- [Tailscale ACL Docs](https://tailscale.com/acl)
- [Tailscale Serve Docs](https://tailscale.com/serve)
- [bubblewrap Manual](https://github.com/containers/bubblewrap)
- [Hermes Agent](https://github.com/mamercad/hermes)

---

*Security guidance by Emtesseract. Report vulnerabilities at hello@emtesseract.com.*
