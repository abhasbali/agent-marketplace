"""
API Key management for agent access control.
Generates sk-* format API keys and manages access to agents.
"""
import secrets
import hashlib
import time
import logging
from typing import Optional, Dict, List, Tuple
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)

# In-memory API key store (replace with database in production)
# Format: {key_hash: {user_id, agent_name, created_at, expires_at, status, last_used, usage_count}}
API_KEYS_DB: Dict[str, dict] = {}

# Index for quick lookup: {user_id}_{agent_name} -> [key_hashes]
USER_AGENT_KEYS: Dict[str, List[str]] = {}


def generate_api_key(user_id: str, agent_name: str, expires_in_days: Optional[int] = 90) -> Tuple[str, str]:
    """
    Generate a new API key for a user to access a specific agent.
    
    Args:
        user_id: User ID
        agent_name: Name of the agent to access (e.g., 'code', 'research')
        expires_in_days: Days until expiration (None = no expiration)
    
    Returns:
        Tuple of (api_key, key_id)
        - api_key: The actual key in format "sk-..." (show to user once)
        - key_id: Internal key ID for tracking
    """
    # Generate random bytes and prefix with 'sk-' (like OpenAI)
    random_bytes = secrets.token_urlsafe(32)
    api_key = f"sk-{random_bytes}"
    
    # Store hash of key for security
    key_hash = hashlib.sha256(api_key.encode()).hexdigest()
    
    # Generate unique key ID
    key_id = secrets.token_hex(8)
    
    # Set expiration
    expires_at = None
    if expires_in_days:
        expires_at = time.time() + (expires_in_days * 86400)
    
    # Store key info
    API_KEYS_DB[key_hash] = {
        "key_id": key_id,
        "user_id": user_id,
        "agent_name": agent_name,
        "created_at": time.time(),
        "expires_at": expires_at,
        "status": "active",
        "last_used": None,
        "usage_count": 0,
    }
    
    # Add to user-agent index
    index_key = f"{user_id}_{agent_name}"
    if index_key not in USER_AGENT_KEYS:
        USER_AGENT_KEYS[index_key] = []
    USER_AGENT_KEYS[index_key].append(key_hash)
    
    logger.info(f"Generated API key for {user_id}/{agent_name} (key_id: {key_id})")
    return api_key, key_id


def verify_api_key(api_key: str) -> Optional[dict]:
    """
    Verify an API key and return its metadata if valid.
    Updates last_used and usage_count on successful verification.
    
    Args:
        api_key: The API key to verify (sk-...)
    
    Returns:
        Key metadata dict if valid, None otherwise
    """
    if not api_key or not api_key.startswith("sk-"):
        return None
    
    # Hash the provided key
    key_hash = hashlib.sha256(api_key.encode()).hexdigest()
    
    if key_hash not in API_KEYS_DB:
        logger.warning(f"Invalid API key attempt")
        return None
    
    key_info = API_KEYS_DB[key_hash]
    
    # Check if revoked
    if key_info["status"] == "revoked":
        logger.warning(f"Attempt to use revoked key {key_info['key_id']}")
        return None
    
    # Check if expired
    if key_info["expires_at"] and time.time() > key_info["expires_at"]:
        logger.warning(f"Expired API key {key_info['key_id']}")
        key_info["status"] = "expired"
        return None
    
    # Update usage tracking
    key_info["last_used"] = time.time()
    key_info["usage_count"] = key_info.get("usage_count", 0) + 1
    
    logger.debug(f"API key verified: {key_info['key_id']} ({key_info['user_id']}/{key_info['agent_name']})")
    return key_info


def revoke_api_key(key_id: str, user_id: str) -> bool:
    """
    Revoke an API key.
    
    Args:
        key_id: The key ID to revoke
        user_id: User ID (for verification)
    
    Returns:
        True if revoked successfully, False otherwise
    """
    for key_hash, key_info in API_KEYS_DB.items():
        if key_info["key_id"] == key_id and key_info["user_id"] == user_id:
            key_info["status"] = "revoked"
            logger.info(f"Revoked API key {key_id}")
            return True
    
    return False


def list_user_api_keys(user_id: str) -> List[dict]:
    """
    List all API keys for a user (without the actual key values).
    
    Args:
        user_id: User ID
    
    Returns:
        List of API key info (without actual keys)
    """
    keys = []
    for key_hash, key_info in API_KEYS_DB.items():
        if key_info["user_id"] == user_id:
            keys.append({
                "key_id": key_info["key_id"],
                "agent_name": key_info["agent_name"],
                "created_at": datetime.fromtimestamp(key_info["created_at"]).isoformat(),
                "expires_at": datetime.fromtimestamp(key_info["expires_at"]).isoformat() if key_info["expires_at"] else None,
                "status": key_info["status"],
                "last_used": datetime.fromtimestamp(key_info["last_used"]).isoformat() if key_info["last_used"] else None,
                "usage_count": key_info["usage_count"],
            })
    
    return keys


def list_user_agents(user_id: str) -> set:
    """
    Get list of agents the user has API keys for.
    
    Args:
        user_id: User ID
    
    Returns:
        Set of agent names user has access to
    """
    agents = set()
    for key_hash, key_info in API_KEYS_DB.items():
        if key_info["user_id"] == user_id and key_info["status"] == "active":
            # Check if not expired
            if not key_info["expires_at"] or time.time() <= key_info["expires_at"]:
                agents.add(key_info["agent_name"])
    
    return agents


def has_agent_access(user_id: str, agent_name: str) -> bool:
    """Check if user has valid access to an agent."""
    agents = list_user_agents(user_id)
    return agent_name in agents
