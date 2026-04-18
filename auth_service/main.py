"""
Authentication Service - handles login, token management, user registry.
Runs on port 8000.
"""
import logging
import os
import sys
import time

from dotenv import load_dotenv
load_dotenv()

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from fastapi import FastAPI, HTTPException, Response, Cookie, Depends, status, Header
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import OAuth2PasswordRequestForm
from pydantic import BaseModel, Field
from typing import Optional

from auth_service.jwt_handler import (
    hash_password,
    verify_password,
    create_access_token,
    create_refresh_token,
    verify_refresh_token,
    ACCESS_TOKEN_EXPIRE_MINUTES,
)
from auth_service.api_keys import (
    generate_api_key,
    verify_api_key,
    revoke_api_key,
    list_user_api_keys,
    list_user_agents,
)
from auth_service.database import get_user, get_user_by_id, create_user, get_all_users, user_exists
from common.models import APIKeyResponse, APIKeyInfo
from common.middleware import setup_logging

setup_logging("auth-service")
logger = logging.getLogger(__name__)

START_TIME = time.time()

app = FastAPI(
    title="Auth Service",
    description="JWT authentication for multi-agent platform",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=os.getenv("CORS_ORIGINS", "http://localhost:3000").split(","),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- In-memory store (only for refresh tokens and API key blacklist) ---
REFRESH_TOKEN_BLACKLIST: set = set()


def get_current_user(authorization: Optional[str] = Header(None)) -> Optional[dict]:
    """
    Extract user from Bearer token using Header dependency.
    
    Args:
        authorization: Authorization header value
    
    Returns:
        User info dict or None
    """
    if not authorization or not authorization.startswith("Bearer "):
        return None
    
    token = authorization[7:]  # Remove "Bearer " prefix
    from auth_service.jwt_handler import verify_access_token
    
    payload = verify_access_token(token)
    if not payload:
        return None
    
    user_id = payload.get("sub")
    user = get_user_by_id(user_id)
    return user if user else None
class LoginRequest(BaseModel):
    username: str
    password: str


class RegisterRequest(BaseModel):
    username: str
    password: str = Field(min_length=8)
    email: str  # Email validation done in frontend


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int = ACCESS_TOKEN_EXPIRE_MINUTES * 60
    role: str
    username: str


class UserInfo(BaseModel):
    user_id: str
    username: str
    email: str
    role: str


class BuyAgentRequest(BaseModel):
    agent_name: str
    expires_in_days: Optional[int] = 90


class RevokeKeyRequest(BaseModel):
    key_id: str


# Available agents in the marketplace
AVAILABLE_AGENTS = [
    {"name": "planner", "description": "Decompose tasks into subtasks"},
    {"name": "research", "description": "Research and synthesize information"},
    {"name": "code", "description": "Generate, debug, and review code"},
    {"name": "data", "description": "Analyze data and generate insights"},
    {"name": "execution", "description": "Execute tools and manage workflows"},
    {"name": "orchestrator", "description": "Master agent orchestrator"},
]



@app.on_event("startup")
async def startup_event():
    """Initialize default users on startup."""
    from auth_service.database import init_default_users
    init_default_users()


@app.get("/health")
async def health():
    return {
        "status": "healthy",
        "service": "auth-service",
        "uptime_seconds": round(time.time() - START_TIME, 2),
    }


@app.post("/auth/login", response_model=TokenResponse)
async def login(request: LoginRequest, response: Response):
    user = get_user(request.username)
    if not user or not verify_password(request.password, user["hashed_password"]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
        )
    if not user["active"]:
        raise HTTPException(status_code=403, detail="Account disabled")

    access_token = create_access_token(
        subject=user["user_id"],
        role=user["role"],
    )
    refresh_token = create_refresh_token(
        subject=user["user_id"],
        role=user["role"],
    )

    # Set refresh token as HttpOnly cookie
    response.set_cookie(
        key="refresh_token",
        value=refresh_token,
        httponly=True,
        secure=os.getenv("ENVIRONMENT", "development") == "production",
        samesite="lax",
        max_age=7 * 24 * 3600,
        path="/auth/refresh",
    )

    logger.info(f"User '{user['username']}' logged in successfully")
    return TokenResponse(
        access_token=access_token,
        role=user["role"],
        username=user["username"],
    )


@app.post("/auth/refresh", response_model=TokenResponse)
async def refresh_token(
    response: Response,
    refresh_token: Optional[str] = Cookie(None),
):
    if not refresh_token or refresh_token in REFRESH_TOKEN_BLACKLIST:
        raise HTTPException(status_code=401, detail="Invalid or missing refresh token")

    payload = verify_refresh_token(refresh_token)
    if not payload:
        raise HTTPException(status_code=401, detail="Expired or invalid refresh token")

    user_id = payload["sub"]
    user = get_user_by_id(user_id)
    if not user or not user["active"]:
        raise HTTPException(status_code=401, detail="User not found or disabled")

    # Rotate refresh token (blacklist old one)
    REFRESH_TOKEN_BLACKLIST.add(refresh_token)
    new_access = create_access_token(subject=user_id, role=user["role"])
    new_refresh = create_refresh_token(subject=user_id, role=user["role"])

    response.set_cookie(
        key="refresh_token",
        value=new_refresh,
        httponly=True,
        secure=os.getenv("ENVIRONMENT", "development") == "production",
        samesite="lax",
        max_age=7 * 24 * 3600,
        path="/auth/refresh",
    )

    return TokenResponse(
        access_token=new_access,
        role=user["role"],
        username=user["username"],
    )


@app.post("/auth/logout")
async def logout(response: Response, refresh_token: Optional[str] = Cookie(None)):
    if refresh_token:
        REFRESH_TOKEN_BLACKLIST.add(refresh_token)
    response.delete_cookie("refresh_token")
    return {"message": "Logged out successfully"}


@app.post("/auth/register", response_model=UserInfo)
async def register(request: RegisterRequest):
    try:
        logger.info(f"Register attempt: username={request.username}, email={request.email}")
        
        if user_exists(request.username):
            logger.warning(f"Registration failed: username '{request.username}' already exists")
            raise HTTPException(status_code=409, detail="Username already exists")
        
        # hash_password handles truncation to 72 bytes for bcrypt
        logger.info(f"Calling hash_password for password length: {len(request.password)}")
        hashed_pw = hash_password(request.password)
        logger.info(f"Password hashed successfully: {hashed_pw[:20]}...")
        
        logger.info(f"Creating user in database")
        success = create_user(
            user_id=request.username,
            username=request.username,
            email=request.email,
            hashed_password=hashed_pw,
            role="user"
        )
        
        if not success:
            logger.error(f"Failed to create user in database")
            raise HTTPException(status_code=500, detail="Failed to create user")
        
        logger.info(f"Retrieving created user from database")
        user = get_user(request.username)
        if not user:
            logger.error(f"User created but not found when retrieved")
            raise HTTPException(status_code=500, detail="User created but not found")
        
        logger.info(f"New user registered successfully: {request.username}")
        return UserInfo(**{k: v for k, v in user.items() if k != "hashed_password"})
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Registration error: {type(e).__name__}: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Registration failed: {str(e)}")


@app.get("/auth/users", response_model=list[UserInfo])
async def list_users():
    """Admin endpoint - list all users."""
    all_users = get_all_users()
    return [
        UserInfo(**{k: v for k, v in u.items() if k != "hashed_password"})
        for u in all_users
    ]


# --- API Key Management Routes ---

@app.get("/agents/marketplace")
async def list_agents():
    """Get list of available agents to purchase API keys for."""
    return {"agents": AVAILABLE_AGENTS}


@app.post("/agents/buy", response_model=APIKeyResponse)
async def buy_agent(request: BuyAgentRequest, current_user: dict = Depends(get_current_user)):
    """
    Buy access to an agent (generate API key).
    Requires Bearer token from login.
    
    Example:
        curl -X POST http://localhost:8000/agents/buy \\
          -H "Authorization: Bearer <your_token>" \\
          -H "Content-Type: application/json" \\
          -d '{"agent_name": "code", "expires_in_days": 90}'
    """
    if not current_user:
        raise HTTPException(status_code=401, detail="Unauthorized. Use: Authorization: Bearer <token>")
    
    user_id = current_user["user_id"]
    agent_name = request.agent_name
    
    # Verify agent exists
    agent_names = [a["name"] for a in AVAILABLE_AGENTS]
    if agent_name not in agent_names:
        raise HTTPException(status_code=404, detail=f"Agent '{agent_name}' not found")
    
    # Generate API key
    api_key, key_id = generate_api_key(user_id, agent_name, request.expires_in_days)
    
    logger.info(f"User {user_id} purchased access to {agent_name} agent")
    
    from datetime import datetime, timedelta
    expires_at = None
    if request.expires_in_days:
        expires_at = (datetime.utcnow() + timedelta(days=request.expires_in_days)).isoformat()
    
    return APIKeyResponse(
        key_id=key_id,
        api_key=api_key,
        user_id=user_id,
        agent_name=agent_name,
        created_at=datetime.utcnow().isoformat(),
        expires_at=expires_at,
    )


@app.get("/agents/my-keys")
async def get_my_keys(current_user: dict = Depends(get_current_user)):
    """
    Get list of user's API keys and purchased agents.
    
    Example:
        curl http://localhost:8000/agents/my-keys \\
          -H "Authorization: Bearer <your_token>"
    """
    if not current_user:
        raise HTTPException(status_code=401, detail="Unauthorized. Use: Authorization: Bearer <token>")
    
    user_id = current_user["user_id"]
    keys = list_user_api_keys(user_id)
    agents = list_user_agents(user_id)
    
    return {
        "user_id": user_id,
        "username": current_user["username"],
        "api_keys": keys,
        "purchased_agents": sorted(list(agents)),
        "total_keys": len(keys),
    }


@app.post("/agents/revoke-key")
async def revoke_key(request: RevokeKeyRequest, current_user: dict = Depends(get_current_user)):
    """
    Revoke an API key.
    
    Example:
        curl -X POST http://localhost:8000/agents/revoke-key \\
          -H "Authorization: Bearer <your_token>" \\
          -H "Content-Type: application/json" \\
          -d '{"key_id": "abc123def456"}'
    """
    if not current_user:
        raise HTTPException(status_code=401, detail="Unauthorized")
    
    if revoke_api_key(request.key_id, current_user["user_id"]):
        logger.info(f"User {current_user['user_id']} revoked API key {request.key_id}")
        return {"message": "API key revoked successfully"}
    else:
        raise HTTPException(status_code=404, detail="API key not found")


@app.post("/agents/verify-key")
async def verify_key_endpoint(request: dict):
    """
    Verify an API key (for use by agents to validate sk-* keys).
    Internal endpoint - no authentication required, key validation IS the authentication.
    
    Args:
        request: {"api_key": "sk-..."}
    
    Returns:
        {"valid": bool, "user_id": str, "agent_name": str, ...}
    
    Example:
        curl -X POST http://localhost:8000/agents/verify-key \\
          -H "Content-Type: application/json" \\
          -d '{"api_key": "sk-..."}'
    """
    api_key = request.get("api_key", "")
    
    if not api_key or not api_key.startswith("sk-"):
        raise HTTPException(status_code=400, detail="Invalid API key format")
    
    # Use the verify function from api_keys module
    key_info = verify_api_key(api_key)
    
    if not key_info:
        logger.warning(f"API key verification failed")
        raise HTTPException(status_code=401, detail="Invalid or expired API key")
    
    logger.info(f"API key verified for user {key_info['user_id']} / {key_info['agent_name']}")
    
    return {
        "valid": True,
        "user_id": key_info["user_id"],
        "agent_name": key_info["agent_name"],
        "key_id": key_info["key_id"],
        "created_at": key_info["created_at"],
        "expires_at": key_info.get("expires_at"),
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000, log_level="info")
