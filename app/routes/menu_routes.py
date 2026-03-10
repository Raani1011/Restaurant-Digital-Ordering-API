from flask import Blueprint, request, send_file
import io
from app.services.menu_service import (
    get_all_menu_items, get_menu_by_category, get_menu_item,
    create_menu_item, update_menu_item, delete_menu_item
)
from app.middleware.auth import require_admin, require_any_staff
from app.utils.validators import (
    success_response, error_response,
    validate_menu_item, VALID_CATEGORIES
)

menu_bp = Blueprint("menu", __name__, url_prefix="/menu")


@menu_bp.get("")
def list_menu():
    """
    GET /menu — List all menu items with pagination.
    Query params: page, per_page, all (admin to see unavailable items)
    """
    page = max(1, int(request.args.get("page", 1)))
    per_page = min(50, max(1, int(request.args.get("per_page", 10))))
    available_only = request.args.get("all", "false").lower() != "true"

    result = get_all_menu_items(page=page, per_page=per_page, available_only=available_only)
    return success_response(result, f"Retrieved {len(result['items'])} menu items")


@menu_bp.get("/categories")
def list_categories():
    """GET /menu/categories — List all valid menu categories."""
    return success_response({"categories": VALID_CATEGORIES}, "Available categories")


@menu_bp.get("/category/<string:category>")
def menu_by_category(category: str):
    """GET /menu/category/{category} — Get items for a specific category."""
    if category not in VALID_CATEGORIES:
        return error_response(
            f"Invalid category. Choose from: {', '.join(VALID_CATEGORIES)}", 404
        )
    page = max(1, int(request.args.get("page", 1)))
    per_page = min(50, max(1, int(request.args.get("per_page", 10))))
    result = get_menu_by_category(category, page=page, per_page=per_page)
    return success_response(result, f"Items in '{category}'")


@menu_bp.get("/<int:item_id>")
def get_item(item_id: int):
    """GET /menu/{id} — Get a single menu item."""
    item = get_menu_item(item_id)
    if not item:
        return error_response(f"Menu item {item_id} not found", 404)
    return success_response(item)


@menu_bp.post("")
@require_admin
def add_item():
    """POST /menu — Add a new menu item (Admin only)."""
    data = request.get_json(silent=True)
    if not data:
        return error_response("Request body must be JSON")

    validated, err = validate_menu_item(data, require_all=True)
    if err:
        return error_response(err)

    item = create_menu_item(validated)
    return success_response(item, "Menu item created", 201)


@menu_bp.put("/<int:item_id>")
@require_admin
def update_item(item_id: int):
    """PUT /menu/{id} — Update a menu item (Admin only)."""
    data = request.get_json(silent=True)
    if not data:
        return error_response("Request body must be JSON")

    validated, err = validate_menu_item(data, require_all=False)
    if err:
        return error_response(err)

    item = update_menu_item(item_id, validated)
    if not item:
        return error_response(f"Menu item {item_id} not found", 404)
    return success_response(item, "Menu item updated")


@menu_bp.delete("/<int:item_id>")
@require_admin
def remove_item(item_id: int):
    """DELETE /menu/{id} — Delete a menu item (Admin only)."""
    deleted = delete_menu_item(item_id)
    if not deleted:
        return error_response(f"Menu item {item_id} not found", 404)
    return success_response({"id": item_id}, "Menu item deleted")