from config import db
from model.enums import utc_now


class Trail(db.Model):
    """Planinarska staza koju objavljuje korisnik sa ulogom autora."""

    __tablename__ = "trails"

    id = db.Column(db.Integer, primary_key=True)
    author_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)

    name = db.Column(db.String(150), nullable=False)
    mountain_range = db.Column(db.String(80), nullable=False, index=True)
    trail_type = db.Column(db.String(30), nullable=False)
    length_km = db.Column(db.Numeric(6, 2), nullable=False)
    elevation_gain_m = db.Column(db.Integer, nullable=False)
    highest_point_m = db.Column(db.Integer, nullable=False)
    # Koordinate najvise tacke (potrebne za vremensku prognozu)
    peak_latitude = db.Column(db.Numeric(9, 6), nullable=False)
    peak_longitude = db.Column(db.Numeric(9, 6), nullable=False)
    season = db.Column(db.String(20), nullable=False)
    start_time_of_day = db.Column(db.String(20), nullable=False)
    estimated_duration_min = db.Column(db.Integer, nullable=False)
    difficulty = db.Column(db.String(20), nullable=False)
    recommended_group_size = db.Column(db.String(30), nullable=False)
    equipment = db.Column(db.Text, nullable=False)
    image = db.Column(db.String(255), nullable=True)

    # Dodatne oznake
    is_marked = db.Column(db.Boolean, nullable=False, default=False)
    has_water_source = db.Column(db.Boolean, nullable=False, default=False)
    has_mountain_hut = db.Column(db.Boolean, nullable=False, default=False)
    kid_friendly = db.Column(db.Boolean, nullable=False, default=False)
    pets_allowed = db.Column(db.Boolean, nullable=False, default=False)

    created_at = db.Column(db.DateTime, nullable=False, default=utc_now)
    updated_at = db.Column(db.DateTime, nullable=False, default=utc_now, onupdate=utc_now)

    author = db.relationship("User", back_populates="trails")
    steps = db.relationship(
        "TrailStep", back_populates="trail", cascade="all, delete-orphan",
        passive_deletes=True, order_by="TrailStep.step_order",
    )
    ratings = db.relationship("Rating", back_populates="trail", cascade="all, delete-orphan", passive_deletes=True)
    favorites = db.relationship("Favorite", back_populates="trail", cascade="all, delete-orphan", passive_deletes=True)
    followers = db.relationship("TrailFollow", back_populates="trail", cascade="all, delete-orphan", passive_deletes=True)
    comments = db.relationship("Comment", back_populates="trail", cascade="all, delete-orphan", passive_deletes=True)
    hike_logs = db.relationship("HikeLog", back_populates="trail", cascade="all, delete-orphan", passive_deletes=True)


class TrailStep(db.Model):
    """Jedna deonica (korak) u opisu rute staze."""

    __tablename__ = "trail_steps"

    id = db.Column(db.Integer, primary_key=True)
    trail_id = db.Column(db.Integer, db.ForeignKey("trails.id", ondelete="CASCADE"), nullable=False, index=True)
    step_order = db.Column(db.Integer, nullable=False)
    description = db.Column(db.Text, nullable=False)

    trail = db.relationship("Trail", back_populates="steps")
