"""Analytics Blueprint — click stats, top links, time series."""

from datetime import datetime, timedelta, timezone
from collections import Counter

from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from sqlalchemy import func

from app.extensions import db, cache
from app.models.url import ShortURL, Click

analytics_bp = Blueprint("analytics", __name__)


@analytics_bp.get("/<shortcode>/clicks")
@jwt_required()
def click_history(shortcode: str):
    """Paginated click history for a specific short URL."""
    user_id = int(get_jwt_identity())
    url = ShortURL.query.filter_by(shortcode=shortcode, user_id=user_id).first_or_404()

    page = request.args.get("page", 1, type=int)
    per_page = min(request.args.get("per_page", 50, type=int), 200)

    pagination = (
        Click.query
        .filter_by(url_id=url.id)
        .order_by(Click.clicked_at.desc())
        .paginate(page=page, per_page=per_page, error_out=False)
    )
    return jsonify(
        shortcode=shortcode,
        total_clicks=url.total_clicks,
        clicks=[c.to_dict() for c in pagination.items],
        page=page,
        pages=pagination.pages,
    )


@analytics_bp.get("/<shortcode>/stats")
@jwt_required()
@cache.cached(timeout=120, key_prefix=lambda: f"stats_{request.view_args['shortcode']}")
def url_stats(shortcode: str):
    """
    Rich analytics for a short URL:
    - Clicks by device type
    - Clicks by browser
    - Top referers
    - Daily click time series (last 30 days)
    - Peak hour of day
    """
    user_id = int(get_jwt_identity())
    url = ShortURL.query.filter_by(shortcode=shortcode, user_id=user_id).first_or_404()

    clicks = Click.query.filter_by(url_id=url.id).all()

    # Device breakdown
    device_counts = Counter(c.device_type or "unknown" for c in clicks)

    # Browser breakdown
    browser_counts = Counter(c.browser or "unknown" for c in clicks)

    # Top referers
    referers = Counter(c.referer or "direct" for c in clicks)
    top_referers = dict(referers.most_common(10))

    # Daily time series (last 30 days)
    now = datetime.now(timezone.utc)
    thirty_days_ago = now - timedelta(days=30)
    recent_clicks = [
        c for c in clicks
        if c.clicked_at.replace(tzinfo=timezone.utc) >= thirty_days_ago
    ]
    daily = Counter(c.clicked_at.strftime("%Y-%m-%d") for c in recent_clicks)

    # Peak hour
    hour_counts = Counter(c.clicked_at.hour for c in clicks)
    peak_hour = hour_counts.most_common(1)[0][0] if hour_counts else None

    return jsonify(
        shortcode=shortcode,
        total_clicks=url.total_clicks,
        unique_ips=len({c.ip_address for c in clicks if c.ip_address}),
        by_device=dict(device_counts),
        by_browser=dict(browser_counts),
        top_referers=top_referers,
        daily_clicks_30d=dict(sorted(daily.items())),
        peak_hour_utc=peak_hour,
    )


@analytics_bp.get("/dashboard")
@jwt_required()
def dashboard():
    """Overview stats for all of a user's links."""
    user_id = int(get_jwt_identity())
    urls = ShortURL.query.filter_by(user_id=user_id).all()

    total_urls = len(urls)
    total_clicks = sum(u.total_clicks for u in urls)
    active_urls = sum(1 for u in urls if u.is_active and not u.is_expired)
    top_links = sorted(urls, key=lambda u: u.total_clicks, reverse=True)[:5]

    return jsonify(
        total_urls=total_urls,
        total_clicks=total_clicks,
        active_urls=active_urls,
        top_links=[
            {"shortcode": u.shortcode, "clicks": u.total_clicks, "title": u.title}
            for u in top_links
        ],
    )
