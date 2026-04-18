"""
JWT token generation, validation, and refresh logic.
"""
import os
import time
import uuid
import logging
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, Optional

from jose import JWTError, jwt
from passlib.context import CryptContext
from passlib.exc import UnknownHashError
import hashlib

logger = logging.getLogger(__name__)

# Load from environment - NEVER hardcode secrets
JWT_SECRET_KEY = os.environ.get("JWT_SECRET_KEY", "REPLACE_THIS_IN_PRODUCTION_ENV")
JWT_ALGORITHM = os.environ.get("JWT_ALGORITHM", "HS256")
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.environ.get("ACCESS_TOKEN_EXPIRE_MINUTES", "30"))
REFRESH_TOKEN_EXPIRE_DAYS = int(os.environ.get("REFRESH_TOKEN_EXPIRE_DAYS", "7"))

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def hash_password(password: str) -> str:
    """Hash password with bcrypt (fallback to SHA256 if bcrypt fails)."""
    # Bcrypt has a hard limit of 72 bytes
    truncated = password[:72] if password else password
    
    logger.info(f"hash_password called with {len(password)} chars, truncating to {len(truncated)} chars")
    
    try:
        result = pwd_context.hash(truncated)
        logger.info(f"Password hashed successfully with bcrypt")
        return result
    except Exception as e:
        # Fallback to SHA256 if bcrypt fails
        logger.warning(f"Bcrypt failed ({type(e).__name__}: {e}), using SHA256 fallback")
        result = hashlib.sha256(truncated.encode()).hexdigest()
        logger.info(f"Password hashed with SHA256 fallback")
        return result


def verify_password(plain: str, hashed: str) -> bool:
    """Verify password against hash. Supports both bcrypt and SHA256 formats."""
    # Truncate to bcrypt limit (72 bytes)
    truncated = plain[:72] if plain else plain
    
    logger.info(f"verify_password called with {len(plain)} chars, truncating to {len(truncated)} chars")
    
    # Try passlib verification first (for bcrypt hashes)
    try:
        result = pwd_context.verify(truncated, hashed)
        logger.info(f"Password verified successfully with bcrypt")
        return result
    except UnknownHashError:
        # Fallback: if hash is not recognized by passlib, try SHA256 hex comparison
        logger.info(f"Hash not recognized by passlib, trying SHA256 fallback")
        try:
            plain_hash = hashlib.sha256(truncated.encode()).hexdigest()
            result = plain_hash == hashed
            logger.info(f"Password verification result with SHA256: {result}")
            return result
        except Exception as e:
            logger.error(f"SHA256 verification failed: {e}")
            return False
    except Exception as e:
        logger.error(f"Password verification failed: {type(e).__name__}: {e}")
        return False


def create_access_token(
    subject: str,
    role: str = "user",
    extra: Optional[Dict[str, Any]] = None,
) -> str:
    now = datetime.now(timezone.utc)
    expire = now + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    payload = {
        "sub": subject,
        "role": role,
        "type": "access",
        "iat": now,
        "exp": expire,
        "jti": str(uuid.uuid4()),
    }
    if extra:
        payload.update(extra)
    return jwt.encode(payload, JWT_SECRET_KEY, algorithm=JWT_ALGORITHM)


def create_refresh_token(subject: str, role: str = "user") -> str:
    now = datetime.now(timezone.utc)
    expire = now + timedelta(days=REFRESH_TOKEN_EXPIRE_DAYS)
    payload = {
        "sub": subject,
        "role": role,
        "type": "refresh",
        "iat": now,
        "exp": expire,
        "jti": str(uuid.uuid4()),
    }
    return jwt.encode(payload, JWT_SECRET_KEY, algorithm=JWT_ALGORITHM)


def verify_token(token: str) -> Optional[Dict[str, Any]]:
    """Verify and decode a JWT token. Returns payload or None."""
    try:
        payload = jwt.decode(token, JWT_SECRET_KEY, algorithms=[JWT_ALGORITHM])
        return payload
    except JWTError:
        return None


def verify_access_token(token: str) -> Optional[Dict[str, Any]]:
    payload = verify_token(token)
    if payload and payload.get("type") == "access":
        return payload
    return None


def verify_refresh_token(token: str) -> Optional[Dict[str, Any]]:
    payload = verify_token(token)
    if payload and payload.get("type") == "refresh":
        return payload
    return None
