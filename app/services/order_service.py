from app.database import get_db
from app.services.cart_service import get_cart, clear_cart
from app.utils.events import broadcast
import logging

logger = logging.getLogger(__name__)

VALID_STATUS_TRANSITIONS = {
    "Pending": ["Preparing", "Cancelled"],
    "Preparing": ["Ready", "Cancelled"],
    "Ready": ["Delivered"],
    "Delivered": [],
    "Cancelled": [],
}


def _format_order(order_row, items_rows) -> dict:
    order = dict(order_row)
    order["items"] = [dict(r) for r in items_rows]
    return order


def place_order(table_id: int, special_instructions: str = "") -> dict:
    """Convert cart contents into an order."""
    cart = get_cart(table_id)
    if not cart["items"]:
        raise ValueError("Cart is empty — add items before placing an order")

    with get_db() as conn:
        # Verify table
        table = conn.execute(
            "SELECT id FROM restaurant_tables WHERE id = ?", (table_id,)
        ).fetchone()
        if not table:
            raise ValueError(f"Table ID {table_id} not found")

        # Create order
        total = cart["total_amount"]
        cursor = conn.execute(
            """INSERT INTO orders (table_id, special_instructions, total_amount)
               VALUES (?, ?, ?)""",
            (table_id, special_instructions, total),
        )
        order_id = cursor.lastrowid

        # Insert order items
        for item in cart["items"]:
            conn.execute(
                """INSERT INTO order_items
                   (order_id, menu_item_id, quantity, unit_price, special_instructions)
                   VALUES (?, ?, ?, ?, ?)""",
                (order_id, item["menu_item_id"], item["quantity"],
                 item["price"], item.get("special_instructions", "")),
            )

    # Clear cart after order placed
    clear_cart(table_id)

    order = get_order(order_id)

    # Broadcast to kitchen dashboard
    broadcast("new_order", {
        "order_id": order_id,
        "table_id": table_id,
        "total_amount": total,
        "item_count": len(cart["items"]),
    })

    logger.info(f"Order {order_id} placed for table {table_id}, total ₹{total}")
    return order


def get_order(order_id: int) -> dict | None:
    with get_db() as conn:
        order_row = conn.execute(
            """SELECT o.*, t.table_number
               FROM orders o
               JOIN restaurant_tables t ON t.id = o.table_id
               WHERE o.id = ?""",
            (order_id,),
        ).fetchone()
        if not order_row:
            return None

        items_rows = conn.execute(
            """SELECT oi.*, m.name, m.category, m.is_vegetarian,
                      (oi.quantity * oi.unit_price) as subtotal
               FROM order_items oi
               JOIN menu_items m ON m.id = oi.menu_item_id
               WHERE oi.order_id = ?""",
            (order_id,),
        ).fetchall()

    return _format_order(order_row, items_rows)


def get_orders_by_table(table_id: int) -> list[dict]:
    with get_db() as conn:
        order_rows = conn.execute(
            """SELECT o.*, t.table_number
               FROM orders o
               JOIN restaurant_tables t ON t.id = o.table_id
               WHERE o.table_id = ?
               ORDER BY o.placed_at DESC""",
            (table_id,),
        ).fetchall()

    orders = []
    for order_row in order_rows:
        with get_db() as conn:
            items_rows = conn.execute(
                """SELECT oi.*, m.name, m.category, m.is_vegetarian,
                          (oi.quantity * oi.unit_price) as subtotal
                   FROM order_items oi
                   JOIN menu_items m ON m.id = oi.menu_item_id
                   WHERE oi.order_id = ?""",
                (order_row["id"],),
            ).fetchall()
        orders.append(_format_order(order_row, items_rows))

    return orders


def get_kitchen_orders(status_filter: str = None, page: int = 1, per_page: int = 20) -> dict:
    """Return active orders for the kitchen dashboard."""
    offset = (page - 1) * per_page

    with get_db() as conn:
        if status_filter:
            where = "WHERE o.status = ?"
            params_count = (status_filter,)
            params_data = (status_filter, per_page, offset)
        else:
            where = "WHERE o.status NOT IN ('Delivered', 'Cancelled')"
            params_count = ()
            params_data = (per_page, offset)

        total = conn.execute(
            f"SELECT COUNT(*) FROM orders o {where}", params_count
        ).fetchone()[0]

        order_rows = conn.execute(
            f"""SELECT o.*, t.table_number
                FROM orders o
                JOIN restaurant_tables t ON t.id = o.table_id
                {where}
                ORDER BY o.placed_at ASC
                LIMIT ? OFFSET ?""",
            params_data,
        ).fetchall()

    orders = []
    for order_row in order_rows:
        with get_db() as conn:
            items_rows = conn.execute(
                """SELECT oi.*, m.name, m.category, m.is_vegetarian,
                          (oi.quantity * oi.unit_price) as subtotal
                   FROM order_items oi
                   JOIN menu_items m ON m.id = oi.menu_item_id
                   WHERE oi.order_id = ?""",
                (order_row["id"],),
            ).fetchall()
        orders.append(_format_order(order_row, items_rows))

    return {
        "orders": orders,
        "pagination": {
            "page": page,
            "per_page": per_page,
            "total": total,
            "pages": max(1, (total + per_page - 1) // per_page),
        },
    }


def update_order_status(order_id: int, new_status: str, updated_by: str = "") -> dict:
    order = get_order(order_id)
    if not order:
        raise ValueError(f"Order {order_id} not found")

    current_status = order["status"]
    allowed = VALID_STATUS_TRANSITIONS.get(current_status, [])
    if new_status not in allowed:
        raise ValueError(
            f"Cannot transition from '{current_status}' to '{new_status}'. "
            f"Allowed transitions: {allowed or ['none']}"
        )

    with get_db() as conn:
        conn.execute(
            "UPDATE orders SET status = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?",
            (new_status, order_id),
        )

    updated_order = get_order(order_id)

    # Broadcast status change
    broadcast("order_status_update", {
        "order_id": order_id,
        "table_id": order["table_id"],
        "table_number": order["table_number"],
        "old_status": current_status,
        "new_status": new_status,
        "updated_by": updated_by,
    })

    logger.info(f"Order {order_id} status: {current_status} → {new_status}")
    return updated_order