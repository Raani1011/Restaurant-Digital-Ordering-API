import io
import secrets
import base64

try:
    import qrcode
    HAS_QRCODE = True
except ImportError:
    HAS_QRCODE = False

try:
    from PIL import Image, ImageDraw
    HAS_PIL = True
except ImportError:
    HAS_PIL = False


def generate_table_token() -> str:
    return secrets.token_urlsafe(32)


def generate_qr_code(table_number: int, token: str, base_url: str = "http://localhost:5000") -> bytes:
    url = f"{base_url}/menu?table={table_number}&token={token}"
    if HAS_QRCODE:
        qr = qrcode.QRCode(version=1, error_correction=qrcode.constants.ERROR_CORRECT_H, box_size=10, border=4)
        qr.add_data(url)
        qr.make(fit=True)
        img = qr.make_image(fill_color="#1a1a2e", back_color="white")
        if HAS_PIL:
            draw = ImageDraw.Draw(img)
            w, h = img.size
            draw.text((w // 2, h - 20), f"Table {table_number}", fill="#1a1a2e", anchor="mm")
        buf = io.BytesIO()
        img.save(buf, format="PNG")
        buf.seek(0)
        return buf.read()
    else:
        # Minimal white 1x1 PNG placeholder
        return (b'\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01'
                b'\x00\x00\x00\x01\x08\x02\x00\x00\x00\x90wS\xde\x00\x00'
                b'\x00\x0cIDATx\x9cc\xf8\x0f\x00\x00\x01\x01\x00\x05\x18'
                b'\xd4n\x00\x00\x00\x00IEND\xaeB`\x82')


def qr_to_base64(qr_bytes: bytes) -> str:
    return base64.b64encode(qr_bytes).decode("utf-8")