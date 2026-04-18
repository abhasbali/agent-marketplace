"""
Shared middleware for all agents: auth validation, rate limiting, logging.
"""
import logging
import os
import time
from collections import defaultdict
from typing import Callable, Optional

from fastapi import HTTPException, Request, status
from fastapi.responses import JSONResponse

from auth_service.jwt_handler import verify_token

logger = logging.getLogger(__name__)

INTERNAL_AGENT_SECRET = os.getenv("INTERNAL_AGENT_SECRET", "change-this-secret-key")
RATE_LIMIT_REQUESTS = int(os.getenv("RATE_LIMIT_REQUESTS", "60"))
RATE_LIMIT_WINDOW = int(os.getenv("RATE_LIMIT_WINDOW", "60"))  # seconds

# In-memory rate limiter (use Redis in production)
_rate_limit_store: dict = defaultdict(list)


def check_rate_limit(client_id: str) -> bool:
    """Simple sliding window rate limiter."""
    now = time.time()
    window_start = now - RATE_LIMIT_WINDOW
    requests = _rate_limit_store[client_id]
    # Remove old entries
    _rate_limit_store[client_id] = [r for r in requests if r > window_start]
    if len(_rate_limit_store[client_id]) >= RATE_LIMIT_REQUESTS:
        return False
    _rate_limit_store[client_id].append(now)
    return True


async def auth_middleware(request: Request, call_next: Callable):
    """Validate JWT or agent secret on every request."""
    # Allow CORS preflight requests
    if request.method == "OPTIONS":
        return await call_next(request)
    
    # Skip auth for public endpoints
    path = request.url.path.lower()
    
    # Public paths that don't require auth
    public_paths = [
        "/health",
        "/docs",
        "/openapi.json",
        "/redoc",
        "/favicon.ico",
        "/card",
        "/run",
        "/api/",
        "/auth/login",
        "/auth/register",
        "/agents/discover",
        "/agents/public/",
        "/agents/status",
        "/agents/cards",
    ]
    
    # Check if path matches any public endpoint
    is_public = any(path.startswith(p) or path == p for p in public_paths)
    
    if is_public or path == "/" or path == "":
        return await call_next(request)

    # Check for internal agent-to-agent secret
    agent_secret = request.headers.get("X-Agent-Secret")
    if agent_secret == INTERNAL_AGENT_SECRET:
        request.state.user_id = "agent"
        request.state.role = "agent"
        return await call_next(request)

    # Check for JWT Bearer token
    auth_header = request.headers.get("Authorization", "")
    if not auth_header.startswith("Bearer "):
        return JSONResponse(
            status_code=status.HTTP_401_UNAUTHORIZED,
            content={"detail": "Missing or invalid Authorization header"},
            headers={"WWW-Authenticate": "Bearer"},
        )

    token = auth_header[7:]
    payload = verify_token(token)
    if not payload:
        return JSONResponse(
            status_code=status.HTTP_401_UNAUTHORIZED,
            content={"detail": "Invalid or expired token"},
        )

    # Rate limiting
    client_id = payload.get("sub", request.client.host)
    if not check_rate_limit(client_id):
        return JSONResponse(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            content={"detail": "Rate limit exceeded"},
        )

    request.state.user_id = payload.get("sub")
    request.state.role = payload.get("role", "user")
    return await call_next(request)


async def logging_middleware(request: Request, call_next: Callable):
    """Request/response logging."""
    start = time.time()
    response = await call_next(request)
    duration = (time.time() - start) * 1000
    logger.info(
        f"{request.method} {request.url.path} "
        f"→ {response.status_code} [{duration:.0f}ms] "
        f"client={request.client.host}"
    )
    return response


def setup_logging(agent_name: str, level: str = "INFO"):
    """Configure structured logging for an agent."""
    log_level = getattr(logging, level.upper(), logging.INFO)
    logging.basicConfig(
        level=log_level,
        format=f"%(asctime)s [{agent_name}] %(levelname)s %(name)s: %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )
    # Suppress noisy libraries
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("httpcore").setLevel(logging.WARNING)
