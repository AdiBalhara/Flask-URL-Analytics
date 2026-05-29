from datetime import datetime, timezone
from app.extensions import db


class ShortURL(db.Model):
    __tablename__ = "short_urls"

    id = db.Column(db.Integer, primary_key=True)
    original_url = db.Column(db.Text, nullable=False)
    shortcode = db.Column(db.String(16), unique=True, nullable=False, index=True)
    title = db.Column(db.String(200), nullable=True)
    description = db.Column(db.String(500), nullable=True)
    is_active = db.Column(db.Boolean, default=True)
    expires_at = db.Column(db.DateTime, nullable=True)

    # Ownership
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)

    # Tracking
    total_clicks = db.Column(db.Integer, default=0)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = db.Column(db.DateTime, onupdate=lambda: datetime.now(timezone.utc))

    # Relationship
    clicks = db.relationship("Click", backref="url", lazy="dynamic", cascade="all, delete-orphan")

    @property
    def is_expired(self) -> bool:
        if self.expires_at:
            return datetime.now(timezone.utc) > self.expires_at.replace(tzinfo=timezone.utc)
        return False

    def to_dict(self, base_url: str = "http://localhost:5000"):
        return {
            "id": self.id,
            "shortcode": self.shortcode,
            "short_url": f"{base_url}/{self.shortcode}",
            "original_url": self.original_url,
            "title": self.title,
            "description": self.description,
            "is_active": self.is_active,
            "is_expired": self.is_expired,
            "expires_at": self.expires_at.isoformat() if self.expires_at else None,
            "total_clicks": self.total_clicks,
            "created_at": self.created_at.isoformat(),
        }


class Click(db.Model):
    __tablename__ = "clicks"

    id = db.Column(db.Integer, primary_key=True)
    url_id = db.Column(db.Integer, db.ForeignKey("short_urls.id"), nullable=False, index=True)

    # Request metadata
    ip_address = db.Column(db.String(45), nullable=True)
    user_agent = db.Column(db.String(512), nullable=True)
    referer = db.Column(db.String(512), nullable=True)
    country = db.Column(db.String(64), nullable=True)
    device_type = db.Column(db.String(32), nullable=True)  # mobile / desktop / tablet / bot
    browser = db.Column(db.String(64), nullable=True)

    clicked_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), index=True)

    def to_dict(self):
        return {
            "id": self.id,
            "ip_address": self.ip_address,
            "user_agent": self.user_agent,
            "referer": self.referer,
            "country": self.country,
            "device_type": self.device_type,
            "browser": self.browser,
            "clicked_at": self.clicked_at.isoformat(),
        }
