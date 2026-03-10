from app.database import get_db
from app.config import config
import logging

logger = logging.getLogger(__name__)


def _get_item_within_conn(conn, item_id: int) -> dict | None:
    row = conn.execute("SELECT * FROM menu_items WHERE id = ?", (item_id,)).fetchone()
    return dict(row) if row else None


def get_all_menu_items(page: int = 1, per_page: int = None, available_only: bool = True) -> dict:
    per_page = per_page or config.ITEMS_PER_PAGE
    offset = (page - 1) * per_page
    with get_db() as conn:
        where = "WHERE is_available = 1" if available_only else ""
        total = conn.execute(f"SELECT COUNT(*) FROM menu_items {where}").fetchone()[0]
        rows = conn.execute(
            f"SELECT * FROM menu_items {where} ORDER BY category, name LIMIT ? OFFSET ?",
            (per_page, offset),
        ).fetchall()
    return {
        "items": [dict(r) for r in rows],
        "pagination": {"page": page, "per_page": per_page, "total": total,
                       "pages": max(1, (total + per_page - 1) // per_page)},
    }


def get_menu_by_category(category: str, page: int = 1, per_page: int = None) -> dict:
    per_page = per_page or config.ITEMS_PER_PAGE
    offset = (page - 1) * per_page
    with get_db() as conn:
        total = conn.execute(
            "SELECT COUNT(*) FROM menu_items WHERE category = ? AND is_available = 1", (category,)
        ).fetchone()[0]
        rows = conn.execute(
            "SELECT * FROM menu_items WHERE category = ? AND is_available = 1 ORDER BY name LIMIT ? OFFSET ?",
            (category, per_page, offset),
        ).fetchall()
    return {
        "category": category,
        "items": [dict(r) for r in rows],
        "pagination": {"page": page, "per_page": per_page, "total": total,
                       "pages": max(1, (total + per_page - 1) // per_page)},
    }


def get_menu_item(item_id: int) -> dict | None:
    with get_db() as conn:
        return _get_item_within_conn(conn, item_id)


def create_menu_item(data: dict) -> dict:
    with get_db() as conn:
        cursor = conn.execute(
            """INSERT INTO menu_items
               (name, description, category, price, image_url, is_available, is_vegetarian, preparation_time)
               VALUES (:name, :description, :category, :price, :image_url, :is_available, :is_vegetarian, :preparation_time)""",
            {
                "name": data["name"],
                "description": data.get("description", ""),
                "category": data["category"],
                "price": data["price"],
                "image_url": data.get("image_url", ""),
                "is_available": data.get("is_available", True),
                "is_vegetarian": data.get("is_vegetarian", False),
                "preparation_time": data.get("preparation_time", 15),
            },
        )
        item_id = cursor.lastrowid
        item = _get_item_within_conn(conn, item_id)
        logger.info(f"Menu item created: id={item_id}, name={data['name']}")
        return item


def update_menu_item(item_id: int, data: dict) -> dict | None:
    with get_db() as conn:
        existing = _get_item_within_conn(conn, item_id)
        if not existing:
            return None
        fields, values = [], []
        for key in ["name","description","category","price","image_url","is_available","is_vegetarian","preparation_time"]:
            if key in data:
                fields.append(f"{key} = ?")
                values.append(data[key])
        if fields:
            fields.append("updated_at = CURRENT_TIMESTAMP")
            values.append(item_id)
            conn.execute(f"UPDATE menu_items SET {', '.join(fields)} WHERE id = ?", values)
        return _get_item_within_conn(conn, item_id)


def delete_menu_item(item_id: int) -> bool:
    with get_db() as conn:
        existing = _get_item_within_conn(conn, item_id)
        if not existing:
            return False
        conn.execute("DELETE FROM menu_items WHERE id = ?", (item_id,))
        logger.info(f"Menu item {item_id} deleted")
        return True


def seed_menu():
    items = [
        {"name": "Paneer Tikka", "category": "Veg Starters", "price": 280, "is_vegetarian": True, "description": "Marinated cottage cheese grilled in tandoor", "preparation_time": 20},
        {"name": "Hara Bhara Kebab", "category": "Veg Starters", "price": 220, "is_vegetarian": True, "description": "Spinach and peas patties", "preparation_time": 15},
        {"name": "Mushroom Crisps", "category": "Veg Starters", "price": 190, "is_vegetarian": True, "description": "Crispy fried mushrooms with dips", "preparation_time": 12},
        {"name": "Chicken Tikka", "category": "Non-Veg Starters", "price": 340, "is_vegetarian": False, "description": "Tender chicken marinated in spices", "preparation_time": 25},
        {"name": "Seekh Kebab", "category": "Non-Veg Starters", "price": 360, "is_vegetarian": False, "description": "Minced mutton kebabs", "preparation_time": 25},
        {"name": "Fish Fingers", "category": "Non-Veg Starters", "price": 310, "is_vegetarian": False, "description": "Battered fish fillet strips", "preparation_time": 18},
        {"name": "Virgin Mojito", "category": "Mocktails", "price": 150, "is_vegetarian": True, "description": "Mint, lime, soda", "preparation_time": 5},
        {"name": "Watermelon Cooler", "category": "Mocktails", "price": 160, "is_vegetarian": True, "description": "Fresh watermelon with mint", "preparation_time": 5},
        {"name": "Blue Lagoon", "category": "Mocktails", "price": 170, "is_vegetarian": True, "description": "Blue curacao, lemonade, soda", "preparation_time": 5},
        {"name": "Butter Chicken", "category": "Main Course", "price": 380, "is_vegetarian": False, "description": "Chicken in rich tomato-cream sauce", "preparation_time": 30},
        {"name": "Dal Makhani", "category": "Main Course", "price": 260, "is_vegetarian": True, "description": "Black lentils slow-cooked overnight", "preparation_time": 20},
        {"name": "Paneer Butter Masala", "category": "Main Course", "price": 320, "is_vegetarian": True, "description": "Cottage cheese in buttery gravy", "preparation_time": 20},
        {"name": "Biryani (Chicken)", "category": "Main Course", "price": 420, "is_vegetarian": False, "description": "Aromatic basmati rice with spiced chicken", "preparation_time": 35},
        {"name": "Veg Fried Rice", "category": "Main Course", "price": 230, "is_vegetarian": True, "description": "Wok-tossed rice with vegetables", "preparation_time": 15},
        {"name": "Gulab Jamun", "category": "Desserts", "price": 120, "is_vegetarian": True, "description": "Soft khoya dumplings in sugar syrup", "preparation_time": 5},
        {"name": "Chocolate Lava Cake", "category": "Desserts", "price": 190, "is_vegetarian": True, "description": "Warm cake with molten chocolate center", "preparation_time": 15},
        {"name": "Kulfi", "category": "Desserts", "price": 110, "is_vegetarian": True, "description": "Traditional Indian ice cream", "preparation_time": 3},
        {"name": "Masala Chai", "category": "Beverages", "price": 60, "is_vegetarian": True, "description": "Spiced Indian tea", "preparation_time": 5},
        {"name": "Fresh Lime Soda", "category": "Beverages", "price": 80, "is_vegetarian": True, "description": "Freshly squeezed lime with soda", "preparation_time": 3},
        {"name": "Mango Lassi", "category": "Beverages", "price": 120, "is_vegetarian": True, "description": "Chilled mango yogurt drink", "preparation_time": 5},
    ]
    created = 0
    with get_db() as conn:
        for item in items:
            existing = conn.execute("SELECT id FROM menu_items WHERE name = ?", (item["name"],)).fetchone()
            if not existing:
                conn.execute(
                    "INSERT INTO menu_items (name,description,category,price,is_vegetarian,preparation_time) VALUES (?,?,?,?,?,?)",
                    (item["name"], item.get("description",""), item["category"],
                     item["price"], item.get("is_vegetarian",True), item.get("preparation_time",15))
                )
                created += 1
    logger.info(f"Seeded {created} menu items")
    return created