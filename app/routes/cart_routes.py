from flask import Blueprint, request
from app.services.cart_service import (
    get_cart, add_to_cart, remove_from_cart, update_cart_quantity, clear_cart
)
from app.services.table_service import validate_table_token, get_table_by_id
from app.utils.validators import success_response, error_response, validate_cart_add

cart_bp = Blueprint("cart", __name__, url_prefix="/cart")


def _resolve_table(table_id: int, token: str = None) -> tuple[dict | None, str | None]:
    """Resolve and optionally validate a table by ID and QR token."""
    table = get_table_by_id(table_id)
    if not table:
        return None, f"Table ID {table_id} not found"
    if token:
        valid = validate_table_token(table["table_number"], token)
        if not valid:
            return None, "Invalid table token"
    return table, None


@cart_bp.get("/<int:table_id>")
def view_cart(table_id: int):
    """GET /cart/{table_id} — View cart contents for a table."""
    table, err = _resolve_table(table_id)
    if err:
        return error_response(err, 404)

    cart = get_cart(table_id)
    return success_response(cart, f"Cart for table {table['table_number']}")


@cart_bp.post("/add")
def add_item_to_cart():
    """
    POST /cart/add — Add item to cart.
    Body: {table_id, menu_item_id, quantity?, special_instructions?, token?}
    """
    data = request.get_json(silent=True)
    if not data:
        return error_response("Request body must be JSON")

    validated, err = validate_cart_add(data)
    if err:
        return error_response(err)

    table, terr = _resolve_table(validated["table_id"], data.get("token"))
    if terr:
        return error_response(terr, 404)

    try:
        cart = add_to_cart(
            table_id=validated["table_id"],
            menu_item_id=validated["menu_item_id"],
            quantity=validated.get("quantity", 1),
            special_instructions=data.get("special_instructions", ""),
        )
        return success_response(cart, "Item added to cart", 201)
    except ValueError as e:
        return error_response(str(e))


@cart_bp.delete("/remove")
def remove_item_from_cart():
    """
    DELETE /cart/remove — Remove an item from cart.
    Body: {table_id, menu_item_id}
    """
    data = request.get_json(silent=True)
    if not data:
        return error_response("Request body must be JSON")

    for field in ["table_id", "menu_item_id"]:
        if field not in data:
            return error_response(f"'{field}' is required")

    try:
        table_id = int(data["table_id"])
        menu_item_id = int(data["menu_item_id"])
    except (ValueError, TypeError):
        return error_response("'table_id' and 'menu_item_id' must be integers")

    try:
        cart = remove_from_cart(table_id, menu_item_id)
        return success_response(cart, "Item removed from cart")
    except ValueError as e:
        return error_response(str(e), 404)


@cart_bp.put("/update-quantity")
def update_quantity():
    """
    PUT /cart/update-quantity — Update quantity of a cart item.
    Body: {table_id, menu_item_id, quantity}  (quantity=0 removes the item)
    """
    data = request.get_json(silent=True)
    if not data:
        return error_response("Request body must be JSON")

    for field in ["table_id", "menu_item_id", "quantity"]:
        if field not in data:
            return error_response(f"'{field}' is required")

    try:
        table_id = int(data["table_id"])
        menu_item_id = int(data["menu_item_id"])
        quantity = int(data["quantity"])
        if quantity < 0:
            raise ValueError
    except (ValueError, TypeError):
        return error_response("'table_id', 'menu_item_id' must be positive integers; 'quantity' must be >= 0")

    try:
        cart = update_cart_quantity(table_id, menu_item_id, quantity)
        msg = "Item removed" if quantity == 0 else "Quantity updated"
        return success_response(cart, msg)
    except ValueError as e:
        return error_response(str(e), 404)


@cart_bp.delete("/clear/<int:table_id>")
def clear_table_cart(table_id: int):
    """DELETE /cart/clear/{table_id} — Empty the entire cart for a table."""
    table, err = _resolve_table(table_id)
    if err:
        return error_response(err, 404)
    clear_cart(table_id)
    return success_response({"table_id": table_id}, "Cart cleared")