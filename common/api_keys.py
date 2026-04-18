"""
API Key management for AgentOS
Generates and validates API keys for public endpoint access
"""
import secrets
import os
from datetime import datetime, timedelta
from typing import Dict, Optional

# Simple in-memory API key store (use database in production)
# Format: {"sk_xxxx": {"created": timestamp, "expires": timestamp, "name": "string", "active": bool}}
API_KEYS: Dict[str, dict] = {}

def generate_api_key(name: str = "Default", expires_days: int = 365) -> str:
    """
    Generate a new API key.
    
    Args:
        name: Human-readable name for the key
        expires_days: Days until the key expires (0 = never)
    
    Returns:
        API key string (format: sk_xxxxxxxxxxxxxxxxxxxxxxxx)
    """
    # Generate random string
    random_part = secrets.token_urlsafe(32)
    api_key = f"sk_{random_part}"
    
    # Store in memory
    API_KEYS[api_key] = {
        "name": name,
        "created": datetime.utcnow().isoformat(),
        "expires": (datetime.utcnow() + timedelta(days=expires_days)).isoformat() if expires_days > 0 else None,
        "active": True,
        "requests_count": 0,
        "last_used": None
    }
    
    return api_key

def validate_api_key(api_key: str) -> bool:
    """
    Validate if an API key is active and not expired.
    
    Args:
        api_key: The API key to validate
    
    Returns:
        True if valid, False otherwise
    """
    if api_key not in API_KEYS:
        return False
    
    key_info = API_KEYS[api_key]
    
    # Check if active
    if not key_info.get("active", False):
        return False
    
    # Check if expired
    if key_info.get("expires"):
        expires = datetime.fromisoformat(key_info["expires"])
        if datetime.utcnow() > expires:
            return False
    
    # Update last used time and request count
    API_KEYS[api_key]["last_used"] = datetime.utcnow().isoformat()
    API_KEYS[api_key]["requests_count"] = API_KEYS[api_key].get("requests_count", 0) + 1
    
    return True

def revoke_api_key(api_key: str) -> bool:
    """Revoke an API key (disable it)"""
    if api_key in API_KEYS:
        API_KEYS[api_key]["active"] = False
        return True
    return False

def list_api_keys() -> Dict[str, dict]:
    """List all API keys (excluding secret value)"""
    keys_info = {}
    for key, info in API_KEYS.items():
        keys_info[key] = {
            "name": info.get("name", ""),
            "created": info.get("created", ""),
            "expires": info.get("expires", "Never"),
            "active": info.get("active", False),
            "requests_count": info.get("requests_count", 0),
            "last_used": info.get("last_used", "Never")
        }
    return keys_info

def get_api_key_info(api_key: str) -> Optional[dict]:
    """Get info about an API key"""
    if api_key in API_KEYS:
        info = API_KEYS[api_key].copy()
        return info
    return None

# Generate initial API key if none exist
if not API_KEYS:
    DEFAULT_KEY = generate_api_key(name="Default Key", expires_days=0)
    print(f"[API] Generated default API key: {DEFAULT_KEY}")
