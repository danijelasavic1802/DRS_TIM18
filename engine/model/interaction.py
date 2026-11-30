"""Interakcije korisnika sa stazom: ocena, omiljene, pracenje i komentari."""
from config import db
from model.enums import utc_now


class Rating(db.Model):
    """Ocena staze na skali 1-5 (jedan korisnik - jedna ocena po stazi)."""

    __tablename__ = "ratings"
    __table_args__ = (
        db.UniqueConstraint("user_id", "trail_id", name="uq_rating_user_trail"),
        db.CheckConstraint("value BETWEEN 1 AND 5", name="ck_rating_value"),
    )

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    trail_id = db.Column(db.Integer, db.ForeignKey("trails.id", ondelete="CASCADE"), nullable=False, index=True)
    value = db.Column(db.SmallInteger, nullable=False)
    created_at = db.Column(db.DateTime, nullable=False, default=utc_now)

    user = db.relationship("User", back_populates="ratings")
    trail = db.relationship("Trail", back_populates="ratings")


class Favorite(db.Model):
    """Staza u listi omiljenih korisnika."""

    __tablename__ = "favorites"
    __table_args__ = (db.UniqueConstraint("user_id", "trail_id", name="uq_favorite_user_trail"),)

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    trail_id = db.Column(db.Integer, db.ForeignKey("trails.id", ondelete="CASCADE"), nullable=False, index=True)
    created_at = db.Column(db.DateTime, nullable=False, default=utc_now)

    user = db.relationship("User", back_populates="favorites")
    trail = db.relationship("Trail", back_populates="favorites")


class TrailFollow(db.Model):
    """Korisnik prati stazu (dobija real-time obavestenja i upozorenja o nevremenu)."""

    __tablename__ = "trail_follows"
    __table_args__ = (db.UniqueConstraint("user_id", "trail_id", name="uq_follow_user_trail"),)

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    trail_id = db.Column(db.Integer, db.ForeignKey("trails.id", ondelete="CASCADE"), nullable=False, index=True)
    created_at = db.Column(db.DateTime, nullable=False, default=utc_now)

    user = db.relationship("User", back_populates="follows")
    trail = db.relationship("Trail", back_populates="followers")


class Comment(db.Model):
    """Komentar na stazi: naslov, tekst i opciona slika."""

    __tablename__ = "comments"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    trail_id = db.Column(db.Integer, db.ForeignKey("trails.id", ondelete="CASCADE"), nullable=False, index=True)
    title = db.Column(db.String(120), nullable=False)
    text = db.Column(db.Text, nullable=False)
    image = db.Column(db.String(255), nullable=True)
    created_at = db.Column(db.DateTime, nullable=False, default=utc_now)

    user = db.relationship("User", back_populates="comments")
    trail = db.relationship("Trail", back_populates="comments")
