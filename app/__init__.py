"""Flask Application Factory."""

import os
from flask import Flask
from app.config import config_map
from app.extensions import db, migrate, jwt, limiter, cache, cors


def create_app(config_name: str = None) -> Flask:
    config_name = config_name or os.getenv("FLASK_ENV", "default")
    app = Flask(__name__)
    app.config.from_object(config_map[config_name])

    # ── Initialize extensions ─────────────────────────────────────────────
    db.init_app(app)
    migrate.init_app(app, db)
    jwt.init_app(app)
    limiter.init_app(app)
    cache.init_app(app)
    cors.init_app(app, resources={r"/api/*": {"origins": "*"}})

    # ── Register blueprints ───────────────────────────────────────────────
    from app.blueprints.auth import auth_bp
    from app.blueprints.urls import urls_bp
    from app.blueprints.analytics import analytics_bp
    from app.blueprints.redirect import redirect_bp

    app.register_blueprint(auth_bp, url_prefix="/api/auth")
    app.register_blueprint(urls_bp, url_prefix="/api/urls")
    app.register_blueprint(analytics_bp, url_prefix="/api/analytics")
    app.register_blueprint(redirect_bp)   # handles /<shortcode> at root

    # ── JWT error handlers ────────────────────────────────────────────────
    @jwt.expired_token_loader
    def expired_token(jwt_header, jwt_payload):
        return {"error": "Token has expired"}, 401

    @jwt.invalid_token_loader
    def invalid_token(reason):
        return {"error": "Invalid token", "reason": reason}, 401

    # ── Health check ──────────────────────────────────────────────────────
    @app.get("/api/health")
    def health():
        return {"status": "ok", "service": "Flask URL Analytics"}

    return app
