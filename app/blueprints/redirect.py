"""Redirect Blueprint — handles /<shortcode> and records click analytics."""

from flask import Blueprint, redirect, request, abort
from app.extensions import cache
from app.models.url import ShortURL
from app.services.url_service import record_click

redirect_bp = Blueprint("redirect", __name__)


@redirect_bp.get("/<string:shortcode>")
def resolve(shortcode: str):
    """
    Resolve a shortcode → redirect to original URL.
    Tracks: IP, User-Agent, Referer, device type, browser.
    Uses a short-lived cache to reduce DB load on popular links.
    """
    # Avoid catching API routes
    if shortcode.startswith("api"):
        abort(404)

    cache_key = f"redirect_{shortcode}"
    cached = cache.get(cache_key)

    if cached:
        original_url = cached
    else:
        url = ShortURL.query.filter_by(shortcode=shortcode, is_active=True).first()
        if not url or url.is_expired:
            abort(404)
        original_url = url.original_url
        cache.set(cache_key, original_url, timeout=30)

    # Re-fetch for DB write (don't use cached obj across session boundary)
    url_obj = ShortURL.query.filter_by(shortcode=shortcode).first()
    if url_obj:
        record_click(
            url=url_obj,
            ip_address=request.remote_addr,
            user_agent=request.headers.get("User-Agent"),
            referer=request.referrer,
        )

    return redirect(original_url, code=302)
