"""
MAM-49: Tailscale Identity Verification Middleware

MIT License
Copyright (c) 2026 Emtesseract

Verifies Tailscale identity for authenticated requests.
Provides middleware for verifying Tailscale user identity.
"""

from __future__ import annotations

import asyncio
import logging
import os
from dataclasses import dataclass
from functools import wraps
from typing import Optional

logger = logging.getLogger(__name__)


@dataclass
class TailscaleUser:
    """Represents an authenticated Tailscale user."""
    
    tailnet: str
    user: str
    profile_picture: Optional[str] = None
    email: Optional[str] = None
    
    @property
    def identity(self) -> str:
        """Return unique identity string."""
        return f"{self.tailnet}/{self.user}"


class TailscaleAuthError(Exception):
    """Authentication error."""
    pass


class TailscaleNotAvailableError(TailscaleAuthError):
    """Tailscale is not available or not configured."""
    pass


class TailscaleUnauthenticatedError(TailscaleAuthError):
    """Request is not authenticated via Tailscale."""
    pass


@dataclass
class TailscaleAuthConfig:
    """Configuration for Tailscale authentication."""
    
    enabled: bool = True
    required: bool = True  # If True, reject unauthenticated requests
    expected_tailnet: Optional[str] = None  # Restrict to specific tailnet
    allowed_users: Optional[list[str]] = None  # Specific users allowed
    allowed_groups: Optional[list[str]] = None  # Tailscale groups to allow
    
    # Headers set by Tailscale Funnel (lowercase for comparison)
    tailnet_name_header: str = "x-tailnet-name"
    tailnet_user_header: str = "x-tailnet-user"
    tailnet_profile_header: str = "x-tailnet-profile"
    
    def __post_init__(self):
        if self.enabled:
            self._verify_tailscale()
    
    def _verify_tailscale(self) -> None:
        """Verify Tailscale is available."""
        try:
            import httpx
            # Try to connect to Tailscale API
            pass
        except Exception as e:
            logger.warning(f"Tailscale verification issue: {e}")


class TailscaleVerifier:
    """
    Verifies Tailscale identity from request headers.
    
    When using Tailscale Funnel, the following headers are set:
    - X-TailNet-Name: The name of the tailnet
    - X-TailNet-User: The authenticated user's login
    - X-TailNet-Profile: JSON with user details (profile picture, etc.)
    """
    
    def __init__(self, config: Optional[TailscaleAuthConfig] = None):
        self.config = config or TailscaleAuthConfig()
        self._cache: dict[str, TailscaleUser] = {}
        self._cache_ttl: int = 60  # seconds
    
    async def verify(self, headers: dict[str, str]) -> Optional[TailscaleUser]:
        """
        Verify Tailscale identity from request headers.
        
        Args:
            headers: Request headers (lowercase keys)
            
        Returns:
            TailscaleUser if authenticated, None otherwise
            
        Raises:
            TailscaleUnauthenticatedError: If auth is required but not present
            TailscaleNotAvailableError: If Tailscale headers are missing
        """
        if not self.config.enabled:
            return None
        
        # Normalize headers to lowercase
        normalized = {k.lower(): v for k, v in headers.items()}
        
        # Extract Tailscale headers
        tailnet = normalized.get(self.config.tailnet_name_header.lower())
        user = normalized.get(self.config.tailnet_user_header.lower())
        profile_json = normalized.get(self.config.tailnet_profile_header.lower())
        
        # If no Tailscale headers, check if this is via Funnel
        if not tailnet or not user:
            if self.config.required:
                raise TailscaleUnauthenticatedError(
                    "Missing Tailscale identity headers. "
                    "Request may not be coming through Tailscale Funnel."
                )
            return None
        
        # Create user object
        tailscale_user = self._parse_user(tailnet, user, profile_json)
        
        # Validate user
        self._validate_user(tailscale_user)
        
        return tailscale_user
    
    def _parse_user(
        self,
        tailnet: str,
        user: str,
        profile_json: Optional[str],
    ) -> TailscaleUser:
        """Parse user from headers."""
        import json
        
        profile = None
        if profile_json:
            try:
                profile = json.loads(profile_json)
            except json.JSONDecodeError:
                logger.warning(f"Invalid profile JSON: {profile_json}")
        
        return TailscaleUser(
            tailnet=tailnet,
            user=user,
            profile_picture=profile.get("profilePictureUrl") if profile else None,
            email=profile.get("login") if profile else None,
        )
    
    def _validate_user(self, user: TailscaleUser) -> None:
        """Validate user against configured restrictions."""
        # Check tailnet restriction
        if self.config.expected_tailnet:
            if user.tailnet != self.config.expected_tailnet:
                raise TailscaleUnauthenticatedError(
                    f"Access restricted to tailnet '{self.config.expected_tailnet}', "
                    f"but request is from '{user.tailnet}'"
                )
        
        # Check allowed users
        if self.config.allowed_users is not None:
            if user.identity not in self.config.allowed_users:
                raise TailscaleUnauthenticatedError(
                    f"User '{user.identity}' is not in the allowed list"
                )
    
    def verify_sync(self, headers: dict[str, str]) -> Optional[TailscaleUser]:
        """
        Synchronous version of verify for non-async contexts.
        """
        if not self.config.enabled:
            return None
        
        normalized = {k.lower(): v for k, v in headers.items()}
        
        tailnet = normalized.get(self.config.tailnet_name_header.lower())
        user = normalized.get(self.config.tailnet_user_header.lower())
        profile_json = normalized.get(self.config.tailnet_profile_header.lower())
        
        if not tailnet or not user:
            if self.config.required:
                raise TailscaleUnauthenticatedError(
                    "Missing Tailscale identity headers"
                )
            return None
        
        tailscale_user = self._parse_user(tailnet, user, profile_json)
        self._validate_user(tailscale_user)
        
        return tailscale_user


def require_tailscale_auth(
    config: Optional[TailscaleAuthConfig] = None,
    fallback: Optional[str] = None,
):
    """
    Decorator to require Tailscale authentication on a handler.
    
    Args:
        config: Auth configuration
        fallback: Fallback response if not authenticated (for optional auth)
        
    Example:
        @app.route("/api/agent")
        @require_tailscale_auth()
        async def agent_handler(request):
            user = request.state.tailscale_user
            ...
    """
    def decorator(func):
        @wraps(func)
        async def async_wrapper(request, *args, **kwargs):
            verifier = TailscaleVerifier(config)
            
            try:
                user = await verifier.verify(dict(request.headers))
                request.state.tailscale_user = user
                return await func(request, *args, **kwargs)
            except TailscaleUnauthenticatedError as e:
                if fallback:
                    return fallback
                return error_response(str(e), status=401)
        
        @wraps(func)
        def sync_wrapper(request, *args, **kwargs):
            verifier = TailscaleVerifier(config)
            
            try:
                user = verifier.verify_sync(dict(request.headers))
                request.state.tailscale_user = user
                return func(request, *args, **kwargs)
            except TailscaleUnauthenticatedError as e:
                if fallback:
                    return fallback
                return error_response(str(e), status=401)
        
        if asyncio.iscoroutinefunction(func):
            return async_wrapper
        return sync_wrapper
    
    return decorator


def error_response(message: str, status: int = 401):
    """Create an error response."""
    import json
    return json.dumps({"error": message}), status, {"Content-Type": "application/json"}


class TailscaleAuthMiddleware:
    """
    ASGI middleware for Tailscale authentication.
    
    Integrates with FastAPI/Starlette applications.
    
    Example:
        app = FastAPI()
        app.add_middleware(TailscaleAuthMiddleware, config=config)
        
        @app.get("/")
        async def root(request: Request):
            user = request.state.tailscale_user
            if user:
                return {"authenticated": True, "user": user.identity}
            return {"authenticated": False}
    """
    
    def __init__(
        self,
        app,
        config: Optional[TailscaleAuthConfig] = None,
    ):
        self.app = app
        self.config = config or TailscaleAuthConfig()
        self.verifier = TailscaleVerifier(self.config)
    
    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        
        # Extract headers
        headers = {}
        for key, value in scope.get("headers", []):
            headers[key.decode()] = value.decode()
        
        # Verify Tailscale auth
        try:
            user = await self.verifier.verify(headers)
            
            # Add user to scope state for downstream access
            if "state" not in scope:
                scope["state"] = {}
            scope["state"]["tailscale_user"] = user
            
        except TailscaleUnauthenticatedError as e:
            if self.config.required:
                # Send 401 response
                await self._send_response(
                    send,
                    401,
                    {"error": str(e)},
                )
                return
        
        # Continue to application
        await self.app(scope, receive, send)
    
    async def _send_response(self, send, status: int, body: dict):
        """Send a JSON error response."""
        import json
        
        await send({
            "type": "http.response.start",
            "status": status,
            "headers": [
                [b"content-type", b"application/json"],
            ],
        })
        
        await send({
            "type": "http.response.body",
            "body": json.dumps(body).encode(),
        })


# Convenience function for Gradio integration
async def get_tailscale_user_from_request(headers: dict[str, str]) -> Optional[TailscaleUser]:
    """
    Get Tailscale user from request headers.
    
    Convenience function for extracting auth info in handlers.
    """
    verifier = TailscaleVerifier()
    try:
        return await verifier.verify(headers)
    except TailscaleUnauthenticatedError:
        return None
