from flask import jsonify
import re

VALID_CATEGORIES = [
    "Veg Starters", "Non-Veg Starters", "Mocktails",
    "Main Course", "Desserts", "Beverages"
]

VALID_ORDER_STATUSES = ["Pending", "Preparing", "Ready", "Delivered", "Cancelled"]


def validate_menu_item(data: dict, require_all: bool = True) -> tuple[dict | None, str | None]:
    errors = []
    if require_all:
        for field in ["name", "category", "price"]:
            if field not in data:
                errors.append(f"'{field}' is required")

    if "name" in data:
        name = str(data["name"]).strip()
        if not name or len(name) > 200:
            errors.append("'name' must be 1–200 characters")
        data["name"] = name

    if "category" in data:
        if data["category"] not in VALID_CATEGORIES:
            errors.append(f"'category' must be one of: {', '.join(VALID_CATEGORIES)}")

    if "price" in data:
        try:
            price = float(data["price"])
            if price < 0:
                raise ValueError
            data["price"] = price
        except (ValueError, TypeError):
            errors.append("'price' must be a non-negative number")

    if "preparation_time" in data:
        try:
            pt = int(data["preparation_time"])
            if pt < 0:
                raise ValueError
            data["preparation_time"] = pt
        except (ValueError, TypeError):
            errors.append("'preparation_time' must be a non-negative integer (minutes)")

    for bool_field in ["is_available", "is_vegetarian"]:
        if bool_field in data:
            data[bool_field] = bool(data[bool_field])

    if errors:
        return None, "; ".join(errors)
    return data, None


def validate_cart_add(data: dict) -> tuple[dict | None, str | None]:
    errors = []
    for field in ["table_id", "menu_item_id"]:
        if field not in data:
            errors.append(f"'{field}' is required")

    for int_field in ["table_id", "menu_item_id"]:
        if int_field in data:
            try:
                data[int_field] = int(data[int_field])
                if data[int_field] <= 0:
                    raise ValueError
            except (ValueError, TypeError):
                errors.append(f"'{int_field}' must be a positive integer")

    quantity = data.get("quantity", 1)
    try:
        quantity = int(quantity)
        if quantity <= 0:
            raise ValueError
        data["quantity"] = quantity
    except (ValueError, TypeError):
        errors.append("'quantity' must be a positive integer")

    if errors:
        return None, "; ".join(errors)
    return data, None


def validate_order(data: dict) -> tuple[dict | None, str | None]:
    errors = []
    if "table_id" not in data:
        errors.append("'table_id' is required")
    else:
        try:
            data["table_id"] = int(data["table_id"])
            if data["table_id"] <= 0:
                raise ValueError
        except (ValueError, TypeError):
            errors.append("'table_id' must be a positive integer")

    if errors:
        return None, "; ".join(errors)
    return data, None


def success_response(data, message: str = "Success", status: int = 200):
    return jsonify({"status": "success", "message": message, "data": data}), status


def error_response(message: str, status: int = 400):
    return jsonify({"status": "error", "message": message}), status


def paginate(query_result: list, page: int, per_page: int) -> dict:
    total = len(query_result)
    start = (page - 1) * per_page
    end = start + per_page
    return {
        "items": query_result[start:end],
        "pagination": {
            "page": page,
            "per_page": per_page,
            "total": total,
            "pages": max(1, (total + per_page - 1) // per_page),
        },
    }