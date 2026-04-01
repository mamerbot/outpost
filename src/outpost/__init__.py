"""
Outpost - WebUI for multi-agent AI crews.

MIT License
Copyright (c) 2026 Emtesseract

- MAM-47: Gradio WebUI (gradio_app.py)
- MAM-48: sandbox.py - Bubblewrap agent sandboxing
- MAM-49: auth.py - Tailscale identity verification
- MAM-50: rate_limit.py - Per-IP and per-session rate limiting
- MAM-52: CLI entrypoint (cli.py)
"""

__version__ = "0.1.0"

from outpost.sandbox import (
    BubblewrapSandbox,
    SandboxConfig,
    SandboxManager,
)

from outpost.auth import (
    TailscaleAuthConfig,
    TailscaleAuthError,
    TailscaleAuthMiddleware,
    TailscaleUnauthenticatedError,
    TailscaleUser,
    TailscaleVerifier,
    get_tailscale_user_from_request,
    require_tailscale_auth,
)

from outpost.rate_limit import (
    RateLimitConfig,
    RateLimitMiddleware,
    RateLimitResult,
    RateLimiter,
    TokenBucket,
    rate_limit,
)

__all__ = [
    # Version
    "__version__",
    # Sandbox
    "BubblewrapSandbox",
    "SandboxConfig",
    "SandboxManager",
    # Auth
    "TailscaleAuthConfig",
    "TailscaleAuthError",
    "TailscaleAuthMiddleware",
    "TailscaleUnauthenticatedError",
    "TailscaleUser",
    "TailscaleVerifier",
    "get_tailscale_user_from_request",
    "require_tailscale_auth",
    # Rate limiting
    "RateLimitConfig",
    "RateLimitMiddleware",
    "RateLimitResult",
    "RateLimiter",
    "TokenBucket",
    "rate_limit",
]
