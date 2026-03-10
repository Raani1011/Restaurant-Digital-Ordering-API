from app.database import get_db
import logging

logger = logging.getLogger(__name__)


def _enrich_cart(rows) -> list[dict]:
    return [dict(r) for r in rows]


def get_cart(table_id: int) -> dict:
    with get_db() as conn:
        rows = conn.execute(
            """SELECT c.id, c.table_id, c.menu_item_id, c.quantity, c.special_instructions,
                      c.added_at, m.name, m.price, m.category, m.is_vegetarian, m.image_url,
                      (c.quantity * m.price) as subtotal
               FROM cart c
               JOIN menu_items m ON m.id = c.menu_item_id
               WHERE c.table_id = ?
               ORDER BY c.added_at""",
            (table_id,),
        ).fetchall()

    items = [dict(r) for r in rows]
    total = sum(item["subtotal"] for item in items)
    return {
        "table_id": table_id,
        "items": items,
        "item_count": len(items),
        "total_items_quantity": sum(i["quantity"] for i in items),
        "total_amount": round(total, 2),
    }


def add_to_cart(table_id: int, menu_item_id: int, quantity: int = 1,
                special_instructions: str = "") -> dict:
    with get_db() as conn:
        # Check table exists
        table = conn.execute(
            "SELECT id FROM restaurant_tables WHERE id = ?", (table_id,)
        ).fetchone()
        if not table:
            raise ValueError(f"Table ID {table_id} not found")

        # Check menu item exists and is available
        item = conn.execute(
            "SELECT id, is_available FROM menu_items WHERE id = ?", (menu_item_id,)
        ).fetchone()
        if not item:
            raise ValueError(f"Menu item ID {menu_item_id} not found")
        if not item["is_available"]:
            raise ValueError("This menu item is currently unavailable")

        # Upsert: if item already in cart, add quantity
        existing = conn.execute(
            "SELECT id, quantity FROM cart WHERE table_id = ? AND menu_item_id = ?",
            (table_id, menu_item_id),
        ).fetchone()

        if existing:
            new_qty = existing["quantity"] + quantity
            conn.execute(
                "UPDATE cart SET quantity = ?, special_instructions = ? WHERE id = ?",
                (new_qty, special_instructions, existing["id"]),
            )
        else:
            conn.execute(
                """INSERT INTO cart (table_id, menu_item_id, quantity, special_instructions)
                   VALUES (?, ?, ?, ?)""",
                (table_id, menu_item_id, quantity, special_instructions),
            )

    logger.info(f"Cart updated: table={table_id}, item={menu_item_id}, qty={quantity}")
    return get_cart(table_id)


def remove_from_cart(table_id: int, menu_item_id: int) -> dict:
    with get_db() as conn:
        result = conn.execute(
            "DELETE FROM cart WHERE table_id = ? AND menu_item_id = ?",
            (table_id, menu_item_id),
        )
        if result.rowcount == 0:
            raise ValueError("Item not found in cart")
    return get_cart(table_id)


def update_cart_quantity(table_id: int, menu_item_id: int, quantity: int) -> dict:
    if quantity <= 0:
        return remove_from_cart(table_id, menu_item_id)

    with get_db() as conn:
        result = conn.execute(
            "UPDATE cart SET quantity = ? WHERE table_id = ? AND menu_item_id = ?",
            (quantity, table_id, menu_item_id),
        )
        if result.rowcount == 0:
            raise ValueError("Item not found in cart")
    return get_cart(table_id)


def clear_cart(table_id: int):
    with get_db() as conn:
        conn.execute("DELETE FROM cart WHERE table_id = ?", (table_id,))
    logger.info(f"Cart cleared for table {table_id}")