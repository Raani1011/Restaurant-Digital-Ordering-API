import jwt
import hashlib
import os
from functools import wraps
from flask import request, jsonify, g
from datetime import datetime, timedelta
from app.config import config
from app.database import get_db
import logging

logger = logging.getLogger(__name__)


def hash_password(password: str) -> str:
    salt = os.urandom(16).hex()
    hashed = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), 260000)
    return f"{salt}:{hashed.hex()}"


def verify_password(password: str, stored_hash: str) -> bool:
    try:
        salt, hash_hex = stored_hash.split(":")
        hashed = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), 260000)
        return hashed.hex() == hash_hex
    except Exception:
        return False


def generate_token(user_id: int, username: str, role: str) -> str:
    payload = {
        "sub": user_id,
        "username": username,
        "role": role,
        "exp": datetime.utcnow() + timedelta(hours=config.JWT_EXPIRY_HOURS),
        "iat": datetime.utcnow(),
    }
    return jwt.encode(payload, config.SECRET_KEY, algorithm=config.JWT_ALGORITHM)


def decode_token(token: str) -> dict:
    return jwt.decode(token, config.SECRET_KEY, algorithms=[config.JWT_ALGORITHM])


def require_auth(*allowed_roles):
    """Decorator: require JWT auth, optionally restrict to specific roles."""
    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            auth_header = request.headers.get("Authorization", "")
            if not auth_header.startswith("Bearer "):
                return jsonify({"error": "Missing or invalid Authorization header"}), 401
            token = auth_header.split(" ", 1)[1]
            try:
                payload = decode_token(token)
                g.current_user = payload
                if allowed_roles and payload.get("role") not in allowed_roles:
                    return jsonify({"error": "Insufficient permissions"}), 403
            except jwt.ExpiredSignatureError:
                return jsonify({"error": "Token expired"}), 401
            except jwt.InvalidTokenError as e:
                return jsonify({"error": f"Invalid token: {str(e)}"}), 401
            return fn(*args, **kwargs)
        return wrapper
    return decorator


def require_admin(fn):
    return require_auth("admin")(fn)


def require_kitchen(fn):
    return require_auth("admin", "kitchen")(fn)


def require_any_staff(fn):
    return require_auth("admin", "kitchen", "waiter")(fn)