from app.database import get_db
from app.utils.qr_generator import generate_table_token, generate_qr_code, qr_to_base64
import logging

logger = logging.getLogger(__name__)


def _row(conn, table_id):
    r = conn.execute("SELECT * FROM restaurant_tables WHERE id = ?", (table_id,)).fetchone()
    return dict(r) if r else None


def create_table(table_number: int, capacity: int = 4) -> dict:
    token = generate_table_token()
    with get_db() as conn:
        existing = conn.execute("SELECT id FROM restaurant_tables WHERE table_number = ?", (table_number,)).fetchone()
        if existing:
            raise ValueError(f"Table {table_number} already exists")
        cursor = conn.execute(
            "INSERT INTO restaurant_tables (table_number, capacity, qr_code_token) VALUES (?,?,?)",
            (table_number, capacity, token),
        )
        return _row(conn, cursor.lastrowid)


def get_all_tables() -> list[dict]:
    with get_db() as conn:
        rows = conn.execute("SELECT * FROM restaurant_tables ORDER BY table_number").fetchall()
        return [dict(r) for r in rows]


def get_table_by_number(table_number: int) -> dict | None:
    with get_db() as conn:
        row = conn.execute("SELECT * FROM restaurant_tables WHERE table_number = ?", (table_number,)).fetchone()
        return dict(row) if row else None


def get_table_by_id(table_id: int) -> dict | None:
    with get_db() as conn:
        row = conn.execute("SELECT * FROM restaurant_tables WHERE id = ?", (table_id,)).fetchone()
        return dict(row) if row else None


def validate_table_token(table_number: int, token: str) -> dict | None:
    with get_db() as conn:
        row = conn.execute(
            "SELECT * FROM restaurant_tables WHERE table_number = ? AND qr_code_token = ?",
            (table_number, token),
        ).fetchone()
        return dict(row) if row else None


def get_table_qr(table_number: int, base_url: str) -> tuple[bytes, str]:
    with get_db() as conn:
        row = conn.execute(
            "SELECT qr_code_token FROM restaurant_tables WHERE table_number = ?", (table_number,)
        ).fetchone()
    if not row:
        raise ValueError(f"Table {table_number} not found")
    png = generate_qr_code(table_number, row["qr_code_token"], base_url)
    return png, qr_to_base64(png)


def seed_tables(count: int = 10):
    created = 0
    with get_db() as conn:
        for i in range(1, count + 1):
            existing = conn.execute("SELECT id FROM restaurant_tables WHERE table_number=?", (i,)).fetchone()
            if not existing:
                token = generate_table_token()
                conn.execute(
                    "INSERT INTO restaurant_tables (table_number, capacity, qr_code_token) VALUES (?,?,?)",
                    (i, 4, token)
                )
                created += 1
    logger.info(f"Seeded {created} new tables")
    return created