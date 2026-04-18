"""
API Key verification helper for agents.
Agents call the auth service to verify API keys instead of maintaining local storage.
"""
import requests
import logging
from typing import Optional, Dict

logger = logging.getLogger(__name__)

# Auth service endpoint for API key verification
AUTH_SERVICE_URL = "http://localhost:8000"
VERIFY_KEY_ENDPOINT = f"{AUTH_SERVICE_URL}/agents/verify-key"


def verify_api_key_with_auth_service(api_key: str) -> Optional[Dict]:
    """
    Verify an API key by querying the auth service.
    
    Args:
        api_key: The API key to verify (sk-...)
    
    Returns:
        Key metadata dict if valid, None otherwise
        Format: {"valid": True, "user_id": str, "agent_name": str, "key_id": str, ...}
    """
    if not api_key or not api_key.startswith("sk-"):
        logger.warning(f"Invalid API key format: {api_key[:10] if api_key else 'None'}")
        return None
    
    try:
        response = requests.post(
            VERIFY_KEY_ENDPOINT,
            json={"api_key": api_key},
            timeout=5
        )
        
        if response.status_code == 200:
            key_info = response.json()
            logger.info(f"API key verified for user {key_info.get('user_id')}")
            return key_info
        else:
            error_detail = response.json().get("detail", "Unknown error")
            logger.warning(f"API key verification failed: {error_detail}")
            return None
            
    except requests.exceptions.ConnectionError:
        logger.error(f"Cannot connect to auth service at {AUTH_SERVICE_URL}")
        logger.warning("Allowing request without API key verification (auth service unavailable)")
        # In production, you might want to fail-closed instead of fail-open
        return None
    except Exception as e:
        logger.error(f"Error verifying API key: {type(e).__name__}: {e}")
        return None
