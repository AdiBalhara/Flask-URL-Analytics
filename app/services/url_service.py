"""URL Service — shortcode generation, QR code creation, URL validation."""

import random
import string
import io
import base64
from urllib.parse import urlparse

import qrcode
from qrcode.image.pure import PyPNGImage

from app.extensions import db
from app.models.url import ShortURL, Click


SHORTCODE_CHARS = string.ascii_letters + string.digits
SHORTCODE_LENGTH = 7


def generate_shortcode(length: int = SHORTCODE_LENGTH) -> str:
    """Generate a random URL-safe shortcode and ensure uniqueness."""
    while True:
        code = "".join(random.choices(SHORTCODE_CHARS, k=length))
        if not ShortURL.query.filter_by(shortcode=code).first():
            return code


def is_valid_url(url: str) -> bool:
    """Validate that the URL has a proper scheme and netloc."""
    try:
        result = urlparse(url)
        return all([result.scheme in ("http", "https"), result.netloc])
    except Exception:
        return False


def create_short_url(
    original_url: str,
    user_id: int = None,
    custom_code: str = None,
    title: str = None,
    description: str = None,
    expires_at=None,
) -> ShortURL:
    """Create and persist a new ShortURL."""
    if not is_valid_url(original_url):
        raise ValueError("Invalid URL. Must start with http:// or https://")

    if custom_code:
        if ShortURL.query.filter_by(shortcode=custom_code).first():
            raise ValueError(f"Custom code '{custom_code}' is already taken")
        shortcode = custom_code
    else:
        shortcode = generate_shortcode()

    url = ShortURL(
        original_url=original_url,
        shortcode=shortcode,
        user_id=user_id,
        title=title,
        description=description,
        expires_at=expires_at,
    )
    db.session.add(url)
    db.session.commit()
    return url


def generate_qr_code(url: str) -> str:
    """Generate a QR code for the given URL and return as base64 PNG."""
    qr = qrcode.QRCode(
        version=1,
        error_correction=qrcode.constants.ERROR_CORRECT_H,
        box_size=10,
        border=4,
    )
    qr.add_data(url)
    qr.make(fit=True)
    img = qr.make_image(fill_color="black", back_color="white")

    buffer = io.BytesIO()
    img.save(buffer, format="PNG")
    buffer.seek(0)
    return base64.b64encode(buffer.read()).decode("utf-8")


def record_click(
    url: ShortURL,
    ip_address: str = None,
    user_agent: str = None,
    referer: str = None,
) -> Click:
    """Record a click event and increment the total counter."""
    device_type = _detect_device(user_agent or "")
    browser = _detect_browser(user_agent or "")

    click = Click(
        url_id=url.id,
        ip_address=ip_address,
        user_agent=user_agent,
        referer=referer,
        device_type=device_type,
        browser=browser,
    )
    url.total_clicks += 1
    db.session.add(click)
    db.session.commit()
    return click


def _detect_device(user_agent: str) -> str:
    ua = user_agent.lower()
    if any(k in ua for k in ("bot", "crawler", "spider", "slurp")):
        return "bot"
    if any(k in ua for k in ("ipad", "tablet", "kindle")):
        return "tablet"
    if any(k in ua for k in ("mobile", "android", "iphone", "ipod")):
        return "mobile"
    return "desktop"


def _detect_browser(user_agent: str) -> str:
    ua = user_agent.lower()
    if "edg" in ua:
        return "Edge"
    if "chrome" in ua:
        return "Chrome"
    if "safari" in ua:
        return "Safari"
    if "firefox" in ua:
        return "Firefox"
    if "opera" in ua or "opr" in ua:
        return "Opera"
    return "Unknown"
