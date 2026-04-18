"""
Common data models shared across all agents.
"""
from pydantic import BaseModel, Field
from typing import Any, Dict, List, Optional
from enum import Enum
import time
import uuid
import secrets
from datetime import datetime, timedelta


class AgentRole(str, Enum):
    ADMIN = "admin"
    USER = "user"
    AGENT = "agent"


class TaskStatus(str, Enum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"


class APIKeyStatus(str, Enum):
    ACTIVE = "active"
    REVOKED = "revoked"
    EXPIRED = "expired"


class A2AMessage(BaseModel):
    """Agent-to-Agent communication message format."""
    message_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    from_agent: str
    to_agent: str
    task: str
    context: Dict[str, Any] = Field(default_factory=dict)
    timestamp: float = Field(default_factory=time.time)
    retry_count: int = 0


class AgentRequest(BaseModel):
    """Standard request format for all agents."""
    task: str
    context: Dict[str, Any] = Field(default_factory=dict)
    session_id: Optional[str] = None
    user_id: Optional[str] = None


class ToolCard(BaseModel):
    """Tool/capability metadata for an agent."""
    name: str
    description: str
    input_schema: Dict[str, Any] = Field(default_factory=dict)
    category: Optional[str] = None


class AgentCard(BaseModel):
    """Agent marketplace metadata card."""
    name: str
    description: str
    tools: List[str]
    endpoint: str
    auth_required: bool = True
    version: str = "1.0.0"
    status: str = "active"
    capabilities: List[str] = Field(default_factory=list)


class AgentResponse(BaseModel):
    """Standard response format for all agents."""
    success: bool
    agent_name: str
    task: str
    result: Any
    metadata: Dict[str, Any] = Field(default_factory=dict)
    duration_ms: Optional[float] = None
    error: Optional[str] = None
    timestamp: float = Field(default_factory=time.time)
    # Include skill card and tools metadata when accessed via API key
    skill_card: Optional[AgentCard] = None
    tools: Optional[List[ToolCard]] = None


class HealthStatus(BaseModel):
    """Health check response."""
    status: str
    agent: str
    version: str
    uptime_seconds: float
    llm_connected: bool
    timestamp: float = Field(default_factory=time.time)


class OrchestratorRequest(BaseModel):
    """Request to the orchestrator."""
    query: str
    context: Dict[str, Any] = Field(default_factory=dict)
    session_id: Optional[str] = None
    parallel: bool = False


class OrchestratorResponse(BaseModel):
    """Final response from orchestrator."""
    success: bool
    query: str
    final_answer: str
    steps_taken: List[Dict[str, Any]] = Field(default_factory=list)
    agents_used: List[str] = Field(default_factory=list)
    total_duration_ms: float = 0
    session_id: Optional[str] = None
    timestamp: float = Field(default_factory=time.time)


class APIKey(BaseModel):
    """API Key for accessing agents."""
    key_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str
    agent_name: str
    key_hash: str  # Hashed API key for storage
    created_at: float = Field(default_factory=time.time)
    expires_at: Optional[float] = None
    status: APIKeyStatus = APIKeyStatus.ACTIVE
    last_used: Optional[float] = None
    usage_count: int = 0


class APIKeyResponse(BaseModel):
    """Response when creating API key - only shown once."""
    key_id: str
    api_key: str  # sk-prefix format, shown only once
    user_id: str
    agent_name: str
    created_at: str
    expires_at: Optional[str] = None
    message: str = "Save this key securely. You won't be able to see it again."


class APIKeyInfo(BaseModel):
    """Public info about API key (without the actual key)."""
    key_id: str
    agent_name: str
    created_at: str
    expires_at: Optional[str] = None
    status: APIKeyStatus
    last_used: Optional[str] = None
    usage_count: int
