from flask import Blueprint, request, send_file
import io
from app.services.table_service import (
    create_table, get_all_tables, get_table_by_id,
    get_table_qr, seed_tables
)
from app.middleware.auth import require_admin, require_any_staff
from app.utils.validators import success_response, error_response

tables_bp = Blueprint("tables", __name__, url_prefix="/tables")


@tables_bp.get("")
@require_any_staff
def list_tables():
    """GET /tables — List all restaurant tables (Staff only)."""
    tables = get_all_tables()
    return success_response({"tables": tables, "count": len(tables)})


@tables_bp.get("/<int:table_id>")
def get_table(table_id: int):
    """GET /tables/{table_id} — Get a single table."""
    table = get_table_by_id(table_id)
    if not table:
        return error_response(f"Table {table_id} not found", 404)
    return success_response(table)


@tables_bp.post("")
@require_admin
def add_table():
    """POST /tables — Add a new table (Admin only)."""
    data = request.get_json(silent=True)
    if not data:
        return error_response("Request body must be JSON")

    table_number = data.get("table_number")
    if not table_number:
        return error_response("'table_number' is required")

    try:
        table_number = int(table_number)
        capacity = int(data.get("capacity", 4))
    except (ValueError, TypeError):
        return error_response("'table_number' and 'capacity' must be integers")

    try:
        table = create_table(table_number, capacity)
        return success_response(table, f"Table {table_number} created", 201)
    except ValueError as e:
        return error_response(str(e))


@tables_bp.get("/<int:table_number>/qr")
def get_qr_code(table_number: int):
    """
    GET /tables/{table_number}/qr — Get QR code PNG for a table.
    Query param: format=base64 to get JSON with base64 string instead of PNG file.
    """
    base_url = request.host_url.rstrip("/")
    fmt = request.args.get("format", "png")

    try:
        png_bytes, b64 = get_table_qr(table_number, base_url)
    except ValueError as e:
        return error_response(str(e), 404)

    if fmt == "base64":
        return success_response({
            "table_number": table_number,
            "qr_code_base64": b64,
            "mime_type": "image/png",
        }, "QR code generated")

    return send_file(
        io.BytesIO(png_bytes),
        mimetype="image/png",
        as_attachment=False,
        download_name=f"table_{table_number}_qr.png",
    )


@tables_bp.post("/seed")
@require_admin
def seed():
    """POST /tables/seed — Seed default tables 1–10 (Admin only)."""
    count = request.get_json(silent=True) or {}
    n = int(count.get("count", 10))
    created = seed_tables(n)
    return success_response({"tables_created": created}, f"{created} tables seeded")