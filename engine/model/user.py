from marshmallow import fields
from werkzeug.security import check_password_hash, generate_password_hash

from config import db, ma
from model.enums import Role, utc_now


class User(db.Model):
    """Korisnik platforme (planinar, autor ili administrator)."""

    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    first_name = db.Column(db.String(50), nullable=False)
    last_name = db.Column(db.String(50), nullable=False)
    email = db.Column(db.String(120), nullable=False, unique=True, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    birth_date = db.Column(db.Date, nullable=False)
    gender = db.Column(db.String(1), nullable=False)
    country = db.Column(db.String(60), nullable=False)
    street = db.Column(db.String(100), nullable=False)
    street_number = db.Column(db.String(10), nullable=False)
    role = db.Column(db.String(20), nullable=False, default=Role.PLANINAR)
    profile_image = db.Column(db.String(255), nullable=True)
    created_at = db.Column(db.DateTime, nullable=False, default=utc_now)

    # Brisanjem korisnika brisu se i svi njegovi podaci.
    trails = db.relationship("Trail", back_populates="author", cascade="all, delete-orphan", passive_deletes=True)
    role_requests = db.relationship("RoleRequest", back_populates="user", cascade="all, delete-orphan", passive_deletes=True)
    ratings = db.relationship("Rating", back_populates="user", cascade="all, delete-orphan", passive_deletes=True)
    favorites = db.relationship("Favorite", back_populates="user", cascade="all, delete-orphan", passive_deletes=True)
    follows = db.relationship("TrailFollow", back_populates="user", cascade="all, delete-orphan", passive_deletes=True)
    comments = db.relationship("Comment", back_populates="user", cascade="all, delete-orphan", passive_deletes=True)
    hike_logs = db.relationship("HikeLog", back_populates="user", cascade="all, delete-orphan", passive_deletes=True)
    notifications = db.relationship("Notification", back_populates="user", cascade="all, delete-orphan", passive_deletes=True)

    def set_password(self, password):
        """Lozinka se nikada ne cuva u citljivom obliku, vec samo njen hes."""
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    def __repr__(self):
        return "<User %r>" % self.email


class UserSchema(ma.Schema):
    """Podaci o korisniku koji se vracaju klijentu (bez lozinke)."""

    id = fields.Integer()
    first_name = fields.String()
    last_name = fields.String()
    email = fields.Email()
    birth_date = fields.Date()
    gender = fields.String()
    country = fields.String()
    street = fields.String()
    street_number = fields.String()
    role = fields.String()
    profile_image = fields.String(allow_none=True)
    created_at = fields.DateTime()


class UserBasicSchema(ma.Schema):
    """Skraceni podaci o korisniku (za liste i ugnjezdene prikaze)."""

    id = fields.Integer()
    first_name = fields.String()
    last_name = fields.String()
    email = fields.Email()
    role = fields.String()
    profile_image = fields.String(allow_none=True)
    created_at = fields.DateTime()
