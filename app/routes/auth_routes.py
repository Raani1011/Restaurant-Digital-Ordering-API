from flask import Blueprint, request
from app.services.auth_service import login_user, register_user
from app.middleware.auth import require_admin, require_any_staff
from app.utils.validators import success_response, error_response

auth_bp = Blueprint("auth", __name__, url_prefix="/auth")

VALID_ROLES = ["admin", "kitchen", "waiter"]


@auth_bp.post("/login")
def login():
    """
    POST /auth/login — Login and get JWT token.
    Body: {username, password}
    """
    data = request.get_json(silent=True)
    if not data:
        return error_response("Request body must be JSON")

    username = data.get("username", "").strip()
    password = data.get("password", "")

    if not username:
        return error_response("'username' is required")
    if not password:
        return error_response("'password' is required")

    try:
        result = login_user(username, password)
        return success_response(result, "Login successful")
    except ValueError as e:
        return error_response(str(e), 401)


@auth_bp.post("/register")
@require_admin
def register():
    """
    POST /auth/register — Register staff user (Admin only).
    Body: {username, password, role, full_name?}
    """
    data = request.get_json(silent=True)
    if not data:
        return error_response("Request body must be JSON")

    username = data.get("username", "").strip()
    password = data.get("password", "")
    role = data.get("role", "").strip().lower()
    full_name = data.get("full_name", "").strip()

    if not username:
        return error_response("'username' is required")
    if not password:
        return error_response("'password' is required")
    if not role:
        return error_response("'role' is required")
    if role not in VALID_ROLES:
        return error_response(f"'role' must be one of: {', '.join(VALID_ROLES)}")

    try:
        user = register_user(username, password, role, full_name)
        return success_response(user, f"User '{username}' created", 201)
    except ValueError as e:
        return error_response(str(e))

@auth_bp.get("/me")
@require_any_staff
def me():
    """Return current logged-in user info."""
    from flask import g
    return success_response(g.current_user, "Current user")