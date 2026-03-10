from app.database import get_db
from app.services.order_service import get_orders_by_table
import logging
from datetime import datetime

logger = logging.getLogger(__name__)

TAX_RATE = 0.05       # 5% GST
SERVICE_CHARGE = 0.10  # 10% service charge


def generate_bill(table_id: int) -> dict:
    """Generate a full itemized bill for a table."""
    with get_db() as conn:
        table = conn.execute(
            "SELECT * FROM restaurant_tables WHERE id = ?", (table_id,)
        ).fetchone()
    if not table:
        raise ValueError(f"Table ID {table_id} not found")

    orders = get_orders_by_table(table_id)
    active_orders = [o for o in orders if o["status"] not in ("Cancelled",)]

    if not active_orders:
        raise ValueError("No orders found for this table")

    # Aggregate all items
    all_items: dict[str, dict] = {}
    subtotal = 0.0

    for order in active_orders:
        for item in order["items"]:
            key = str(item["menu_item_id"])
            if key in all_items:
                all_items[key]["quantity"] += item["quantity"]
                all_items[key]["subtotal"] += item["subtotal"]
            else:
                all_items[key] = {
                    "menu_item_id": item["menu_item_id"],
                    "name": item["name"],
                    "category": item["category"],
                    "unit_price": item["unit_price"],
                    "quantity": item["quantity"],
                    "subtotal": item["subtotal"],
                    "is_vegetarian": item["is_vegetarian"],
                }
            subtotal += item["subtotal"]

    tax = round(subtotal * TAX_RATE, 2)
    service_charge = round(subtotal * SERVICE_CHARGE, 2)
    grand_total = round(subtotal + tax + service_charge, 2)

    return {
        "bill": {
            "table_id": table_id,
            "table_number": dict(table)["table_number"],
            "generated_at": datetime.utcnow().isoformat() + "Z",
            "orders": [
                {"order_id": o["id"], "status": o["status"],
                 "placed_at": o["placed_at"], "amount": o["total_amount"]}
                for o in active_orders
            ],
            "items": list(all_items.values()),
            "summary": {
                "subtotal": round(subtotal, 2),
                "tax_rate": f"{TAX_RATE * 100:.0f}%",
                "tax_amount": tax,
                "service_charge_rate": f"{SERVICE_CHARGE * 100:.0f}%",
                "service_charge_amount": service_charge,
                "grand_total": grand_total,
                "currency": "INR",
            },
        }
    }


def get_analytics(days: int = 7) -> dict:
    """Revenue and order analytics for the restaurant owner."""
    with get_db() as conn:
        # Total orders by status
        status_counts = conn.execute(
            """SELECT status, COUNT(*) as count, SUM(total_amount) as revenue
               FROM orders
               WHERE placed_at >= datetime('now', ? || ' days')
               GROUP BY status""",
            (f"-{days}",),
        ).fetchall()

        # Top selling items
        top_items = conn.execute(
            """SELECT m.name, m.category, SUM(oi.quantity) as total_quantity,
                      SUM(oi.quantity * oi.unit_price) as total_revenue
               FROM order_items oi
               JOIN menu_items m ON m.id = oi.menu_item_id
               JOIN orders o ON o.id = oi.order_id
               WHERE o.placed_at >= datetime('now', ? || ' days')
                 AND o.status != 'Cancelled'
               GROUP BY m.id
               ORDER BY total_quantity DESC
               LIMIT 10""",
            (f"-{days}",),
        ).fetchall()

        # Daily revenue
        daily = conn.execute(
            """SELECT date(placed_at) as date,
                      COUNT(*) as order_count,
                      SUM(total_amount) as revenue
               FROM orders
               WHERE placed_at >= datetime('now', ? || ' days')
                 AND status != 'Cancelled'
               GROUP BY date(placed_at)
               ORDER BY date DESC""",
            (f"-{days}",),
        ).fetchall()

        # Category breakdown
        category_revenue = conn.execute(
            """SELECT m.category, SUM(oi.quantity * oi.unit_price) as revenue,
                      SUM(oi.quantity) as items_sold
               FROM order_items oi
               JOIN menu_items m ON m.id = oi.menu_item_id
               JOIN orders o ON o.id = oi.order_id
               WHERE o.placed_at >= datetime('now', ? || ' days')
                 AND o.status != 'Cancelled'
               GROUP BY m.category
               ORDER BY revenue DESC""",
            (f"-{days}",),
        ).fetchall()

    return {
        "period_days": days,
        "order_summary": [dict(r) for r in status_counts],
        "top_selling_items": [dict(r) for r in top_items],
        "daily_revenue": [dict(r) for r in daily],
        "category_breakdown": [dict(r) for r in category_revenue],
    }