from flask import Blueprint, request
from app.services.billing_service import generate_bill, get_analytics
from app.middleware.auth import require_admin,  require_any_staff
from app.utils.validators import success_response, error_response

billing_bp = Blueprint("billing", __name__, url_prefix="/bill")
analytics_bp = Blueprint("analytics", __name__, url_prefix="/analytics")


@billing_bp.get("/<int:table_id>")
def get_bill(table_id: int):
    """
    GET /bill/{table_id} — Generate itemized bill for a table.
    Includes subtotal, tax (5%), service charge (10%), and grand total.
    """
    try:
        bill = generate_bill(table_id)
        return success_response(bill, "Bill generated")
    except ValueError as e:
        return error_response(str(e), 404)


@analytics_bp.get("")
@require_admin
def analytics():
    """
    GET /analytics — Revenue and order analytics (Admin only).
    Query params: days (default 7)
    """
    try:
        days = int(request.args.get("days", 7))
        days = max(1, min(365, days))
    except (ValueError, TypeError):
        days = 7

    data = get_analytics(days)
    return success_response(data, f"Analytics for last {days} days")