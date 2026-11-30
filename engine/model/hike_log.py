from config import db
from model.enums import utc_now


class HikeLog(db.Model):
    """Zapis u dnevniku prelazaka (korisnik je presao stazu)."""

    __tablename__ = "hike_logs"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    trail_id = db.Column(db.Integer, db.ForeignKey("trails.id", ondelete="CASCADE"), nullable=False, index=True)
    hike_date = db.Column(db.Date, nullable=False)
    # Vreme prelaska cuva se u minutima (sati * 60 + minuti) radi lakseg poredjenja rekorda
    duration_min = db.Column(db.Integer, nullable=False)
    distance_km = db.Column(db.Numeric(6, 2), nullable=False)
    weather = db.Column(db.String(20), nullable=False)
    image = db.Column(db.String(255), nullable=True)
    created_at = db.Column(db.DateTime, nullable=False, default=utc_now)

    user = db.relationship("User", back_populates="hike_logs")
    trail = db.relationship("Trail", back_populates="hike_logs")
