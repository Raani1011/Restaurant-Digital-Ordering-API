from app.database import get_db
from app.middleware.auth import hash_password, verify_password, generate_token
import logging

logger = logging.getLogger(__name__)


def register_user(username: str, password: str, role: str, full_name: str = "") -> dict:
    password_hash = hash_password(password)
    with get_db() as conn:
        existing = conn.execute(
            "SELECT id FROM users WHERE username = ?", (username,)
        ).fetchone()
        if existing:
            raise ValueError(f"Username '{username}' already exists")
        
        cursor = conn.execute(
            """INSERT INTO users (username, password_hash, role, full_name)
               VALUES (?, ?, ?, ?)""",
            (username, password_hash, role, full_name),
        )
        user_id = cursor.lastrowid
        logger.info(f"User '{username}' registered with role '{role}'")
        return {"id": user_id, "username": username, "role": role, "full_name": full_name}


def login_user(username: str, password: str) -> dict:
    with get_db() as conn:
        row = conn.execute(
            "SELECT id, username, password_hash, role, full_name, is_active FROM users WHERE username = ?",
            (username,),
        ).fetchone()

    if not row:
        raise ValueError("Invalid username or password")
    if not row["is_active"]:
        raise ValueError("Account is disabled")
    if not verify_password(password, row["password_hash"]):
        raise ValueError("Invalid username or password")

    token = generate_token(row["id"], row["username"], row["role"])
    logger.info(f"User '{username}' logged in")
    return {
        "access_token": token,
        "token_type": "Bearer",
        "user": {
            "id": row["id"],
            "username": row["username"],
            "role": row["role"],
            "full_name": row["full_name"],
        },
    }


def seed_admin_if_missing():
    """Create a default admin account if none exists."""
    with get_db() as conn:
        admin = conn.execute(
            "SELECT id FROM users WHERE role = 'admin' LIMIT 1"
        ).fetchone()
        if not admin:
            register_user("admin", "admin123", "admin", "Restaurant Admin")
            register_user("kitchen", "kitchen123", "kitchen", "Kitchen Staff")
            logger.info("Default admin and kitchen accounts created")