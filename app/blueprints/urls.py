"""URLs Blueprint — CRUD for short URLs + QR code generation."""

from datetime import datetime
from flask import Blueprint, request, jsonify, current_app
from flask_jwt_extended import jwt_required, get_jwt_identity, verify_jwt_in_request

from app.extensions import db, limiter, cache
from app.models.url import ShortURL
from app.services.url_service import create_short_url, generate_qr_code

urls_bp = Blueprint("urls", __name__)


def _optional_user_id():
    """Return user_id if JWT is present, else None."""
    try:
        verify_jwt_in_request(optional=True)
        uid = get_jwt_identity()
        return int(uid) if uid else None
    except Exception:
        return None


@urls_bp.post("/shorten")
@limiter.limit("30 per hour")
def shorten():
    """Create a short URL. Auth is optional — anonymous links are allowed."""
    data = request.get_json() or {}
    original_url = data.get("url", "").strip()
    if not original_url:
        return jsonify(error="url is required"), 400

    user_id = _optional_user_id()
    expires_at = None
    if data.get("expires_at"):
        try:
            expires_at = datetime.fromisoformat(data["expires_at"])
        except ValueError:
            return jsonify(error="Invalid expires_at format (use ISO 8601)"), 400

    try:
        url = create_short_url(
            original_url=original_url,
            user_id=user_id,
            custom_code=data.get("custom_code"),
            title=data.get("title"),
            description=data.get("description"),
            expires_at=expires_at,
        )
    except ValueError as e:
        return jsonify(error=str(e)), 400

    base_url = current_app.config.get("BASE_URL", "http://localhost:5000")
    return jsonify(url=url.to_dict(base_url)), 201


@urls_bp.get("/")
@jwt_required()
def list_urls():
    """List all URLs for the authenticated user."""
    user_id = int(get_jwt_identity())
    page = request.args.get("page", 1, type=int)
    per_page = min(request.args.get("per_page", 20, type=int), 100)
    active_only = request.args.get("active", "false").lower() == "true"

    q = ShortURL.query.filter_by(user_id=user_id)
    if active_only:
        q = q.filter_by(is_active=True)
    q = q.order_by(ShortURL.created_at.desc())

    pagination = q.paginate(page=page, per_page=per_page, error_out=False)
    base_url = current_app.config.get("BASE_URL", "http://localhost:5000")

    return jsonify(
        urls=[u.to_dict(base_url) for u in pagination.items],
        total=pagination.total,
        pages=pagination.pages,
        page=page,
        per_page=per_page,
    )


@urls_bp.get("/<shortcode>")
@cache.cached(timeout=60, key_prefix=lambda: f"url_info_{request.view_args['shortcode']}")
def get_url_info(shortcode: str):
    """Get metadata about a short URL."""
    url = ShortURL.query.filter_by(shortcode=shortcode).first_or_404()
    base_url = current_app.config.get("BASE_URL", "http://localhost:5000")
    return jsonify(url=url.to_dict(base_url))


@urls_bp.patch("/<shortcode>")
@jwt_required()
def update_url(shortcode: str):
    """Update a short URL's metadata (owner only)."""
    user_id = int(get_jwt_identity())
    url = ShortURL.query.filter_by(shortcode=shortcode, user_id=user_id).first_or_404()

    data = request.get_json() or {}
    if "title" in data:
        url.title = data["title"]
    if "description" in data:
        url.description = data["description"]
    if "is_active" in data:
        url.is_active = bool(data["is_active"])
    if "expires_at" in data:
        url.expires_at = datetime.fromisoformat(data["expires_at"]) if data["expires_at"] else None

    db.session.commit()
    cache.delete(f"url_info_{shortcode}")
    base_url = current_app.config.get("BASE_URL", "http://localhost:5000")
    return jsonify(url=url.to_dict(base_url))


@urls_bp.delete("/<shortcode>")
@jwt_required()
def delete_url(shortcode: str):
    """Delete a short URL (owner only)."""
    user_id = int(get_jwt_identity())
    url = ShortURL.query.filter_by(shortcode=shortcode, user_id=user_id).first_or_404()
    db.session.delete(url)
    db.session.commit()
    cache.delete(f"url_info_{shortcode}")
    return jsonify(message=f"Short URL '{shortcode}' deleted")


@urls_bp.get("/<shortcode>/qr")
def get_qr_code(shortcode: str):
    """Generate and return a QR code as base64 PNG."""
    url = ShortURL.query.filter_by(shortcode=shortcode, is_active=True).first_or_404()
    base_url = current_app.config.get("BASE_URL", "http://localhost:5000")
    short_url = f"{base_url}/{shortcode}"

    qr_b64 = generate_qr_code(short_url)
    return jsonify(
        shortcode=shortcode,
        short_url=short_url,
        qr_code=f"data:image/png;base64,{qr_b64}",
    )
