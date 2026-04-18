"""
API Key verification middleware for agents.
Allows agents to accept requests with API keys instead of bearer tokens.
"""
import logging
from typing import Optional, Dict, Any
from fastapi import Header, HTTPException, status

logger = logging.getLogger(__name__)


async def verify_api_key_header(x_api_key: Optional[str] = Header(None)) -> Optional[Dict[str, Any]]:
    """
    FastAPI dependency to verify API key from X-API-Key header.
    
    Usage in agent endpoints:
        @app.post("/run")
        async def run(
            request: AgentRequest,
            api_key_info: Dict = Depends(verify_api_key_header)
        ):
            # api_key_info will be None if no API key provided
            # If invalid, exception will be raised before endpoint is called
    
    Returns:
        API key info dict if valid, None if not provided (will fall back to bearer token)
    """
    if not x_api_key:
        return None
    
    # Import here to avoid circular imports
    from auth_service.api_keys import verify_api_key
    
    key_info = verify_api_key(x_api_key)
    if not key_info:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired API key. Use: X-API-Key: sk-...",
        )
    
    return key_info


def api_key_auth_middleware(agent_name: str):
    """
    Decorator to add API key authentication to agent endpoints.
    
    Usage:
        @app.post("/run")
        @api_key_auth_middleware("code")
        async def run(request: AgentRequest, http_request: Request):
            ...
    
    Args:
        agent_name: Name of the agent (used to verify agent_name in API key)
    """
    def decorator(func):
        async def wrapper(request, http_request, *args, **kwargs):
            # Extract API key from header
            api_key = http_request.headers.get("X-API-Key")
            
            if api_key:
                # If API key provided, verify it
                from auth_service.api_keys import verify_api_key
                
                key_info = verify_api_key(api_key)
                if not key_info:
                    raise HTTPException(
                        status_code=status.HTTP_401_UNAUTHORIZED,
                        detail="Invalid or expired API key",
                    )
                
                # Verify key is for the correct agent
                if key_info["agent_name"] != agent_name:
                    raise HTTPException(
                        status_code=status.HTTP_403_FORBIDDEN,
                        detail=f"This API key is for {key_info['agent_name']} agent, not {agent_name}",
                    )
                
                # Attach user info to request for tracking
                http_request.state.user_id = key_info["user_id"]
                http_request.state.api_key_id = key_info["key_id"]
                http_request.state.authenticated_via_api_key = True
            
            return await func(request, http_request, *args, **kwargs)
        
        return wrapper
    return decorator
