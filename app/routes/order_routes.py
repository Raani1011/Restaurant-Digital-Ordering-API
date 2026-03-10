from flask import Blueprint, request, g
from app.services.order_service import (
    place_order, get_order, get_orders_by_table,
    get_kitchen_orders, update_order_status
)
from app.middleware.auth import require_kitchen, require_any_staff
from app.utils.validators import (
    success_response, error_response,
    validate_order, VALID_ORDER_STATUSES
)

order_bp = Blueprint("orders", __name__, url_prefix="/orders")
kitchen_bp = Blueprint("kitchen", __name__, url_prefix="/kitchen")


# ── Customer-facing order endpoints ──────────────────────────────────────────

@order_bp.post("")
def create_order():
    """
    POST /orders — Place an order from cart.
    Body: {table_id, special_instructions?}
    """
    data = request.get_json(silent=True)
    if not data:
        return error_response("Request body must be JSON")

    validated, err = validate_order(data)
    if err:
        return error_response(err)

    try:
        order = place_order(
            table_id=validated["table_id"],
            special_instructions=data.get("special_instructions", ""),
        )
        return success_response(order, "Order placed successfully", 201)
    except ValueError as e:
        return error_response(str(e))


@order_bp.get("/<int:order_id>")
def get_single_order(order_id: int):
    """GET /orders/{order_id} — Get a specific order by ID."""
    order = get_order(order_id)
    if not order:
        return error_response(f"Order {order_id} not found", 404)
    return success_response(order)


@order_bp.get("/table/<int:table_id>")
def orders_for_table(table_id: int):
    """GET /orders/table/{table_id} — Get all orders for a table."""
    orders = get_orders_by_table(table_id)
    return success_response({"table_id": table_id, "orders": orders})


@order_bp.put("/<int:order_id>/status")
@require_kitchen
def change_order_status(order_id: int):
    """
    PUT /orders/{order_id}/status — Update order status (Kitchen/Admin only).
    Body: {status: "Preparing"|"Ready"|"Delivered"|"Cancelled"}
    """
    data = request.get_json(silent=True)
    if not data:
        return error_response("Request body must be JSON")

    new_status = data.get("status", "").strip()
    if not new_status:
        return error_response("'status' is required")
    if new_status not in VALID_ORDER_STATUSES:
        return error_response(
            f"Invalid status. Must be one of: {', '.join(VALID_ORDER_STATUSES)}"
        )

    try:
        updated_by = g.current_user.get("username", "staff")
        order = update_order_status(order_id, new_status, updated_by=updated_by)
        return success_response(order, f"Order status updated to '{new_status}'")
    except ValueError as e:
        return error_response(str(e))


# ── Kitchen dashboard endpoints ───────────────────────────────────────────────

@kitchen_bp.get("/orders")
@require_kitchen
def kitchen_orders():
    """
    GET /kitchen/orders — Live kitchen dashboard orders.
    Query params: status (optional filter), page, per_page
    """
    status_filter = request.args.get("status")
    if status_filter and status_filter not in VALID_ORDER_STATUSES:
        return error_response(
            f"Invalid status filter. Must be one of: {', '.join(VALID_ORDER_STATUSES)}"
        )

    page = max(1, int(request.args.get("page", 1)))
    per_page = min(50, max(1, int(request.args.get("per_page", 20))))

    result = get_kitchen_orders(status_filter=status_filter, page=page, per_page=per_page)
    return success_response(result, f"Kitchen orders ({len(result['orders'])} active)")


@kitchen_bp.get("/events")
@require_kitchen
def kitchen_events():
    """
    GET /kitchen/events — Server-Sent Events stream for real-time updates.
    Connect with EventSource in browser or curl with Accept: text/event-stream
    """
    from app.utils.events import subscribe, create_sse_response
    q = subscribe()
    return create_sse_response(q)