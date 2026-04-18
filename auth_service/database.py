"""
SQLite Database for user management.
Uses SQLite for persistent user storage.
"""
import sqlite3
import os
from typing import Optional, Dict, List
import hashlib
import logging

logger = logging.getLogger(__name__)

DB_PATH = os.path.join(os.path.dirname(__file__), "users.db")


def init_db():
    """Initialize SQLite database with users table."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    # Create users table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            user_id TEXT PRIMARY KEY,
            username TEXT UNIQUE NOT NULL,
            email TEXT UNIQUE NOT NULL,
            hashed_password TEXT NOT NULL,
            role TEXT DEFAULT 'user',
            active INTEGER DEFAULT 1,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    
    conn.commit()
    conn.close()


def create_user(user_id: str, username: str, email: str, hashed_password: str, role: str = "user") -> bool:
    """Create a new user in the database."""
    if user_exists(username):
        return False
    
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO users (user_id, username, email, hashed_password, role, active)
            VALUES (?, ?, ?, ?, ?, 1)
        """, (user_id, username, email, hashed_password, role))
        conn.commit()
        conn.close()
        logger.info(f"User created: {username}")
        return True
    except sqlite3.IntegrityError as e:
        logger.error(f"Error creating user: {e}")
        return False


def get_user(username: str) -> Optional[Dict]:
    """Get user by username."""
    try:
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM users WHERE username = ?", (username,))
        row = cursor.fetchone()
        conn.close()
        
        if row:
            return dict(row)
        return None
    except Exception as e:
        logger.error(f"Error getting user: {e}")
        return None


def get_user_by_id(user_id: str) -> Optional[Dict]:
    """Get user by user_id."""
    try:
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM users WHERE user_id = ?", (user_id,))
        row = cursor.fetchone()
        conn.close()
        
        if row:
            return dict(row)
        return None
    except Exception as e:
        logger.error(f"Error getting user by ID: {e}")
        return None


def user_exists(username: str) -> bool:
    """Check if user exists."""
    user = get_user(username)
    return user is not None


def get_all_users() -> List[Dict]:
    """Get all users."""
    try:
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM users")
        rows = cursor.fetchall()
        conn.close()
        return [dict(row) for row in rows]
    except Exception as e:
        logger.error(f"Error getting all users: {e}")
        return []


def update_user(username: str, **updates) -> bool:
    """Update user fields."""
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        
        update_fields = ", ".join([f"{k} = ?" for k in updates.keys()])
        values = list(updates.values()) + [username]
        
        cursor.execute(f"UPDATE users SET {update_fields} WHERE username = ?", values)
        conn.commit()
        conn.close()
        return True
    except Exception as e:
        logger.error(f"Error updating user: {e}")
        return False


# Initialize database schema on module load
try:
    init_db()
except Exception as e:
    logger.error(f"Failed to initialize database schema: {e}")


def init_default_users():
    """Create default users (call after app startup)."""
    try:
        from auth_service.jwt_handler import hash_password
        
        # Only create if they don't exist
        if not get_user("admin"):
            admin_password = os.getenv("ADMIN_PASSWORD", "Admin@1234!")
            admin_hash = hash_password(admin_password)
            create_user("admin", "admin", "admin@platform.local", admin_hash, "admin")
            logger.info("Created default admin user")
        
        if not get_user("user1"):
            user_hash = hash_password("User@1234!")
            create_user("user1", "user1", "user1@platform.local", user_hash, "user")
            logger.info("Created default user1")
    except Exception as e:
        logger.error(f"Failed to create default users: {e}")
