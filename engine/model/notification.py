from config import db
from model.enums import utc_now


class Notification(db.Model):
    """
    Obavestenje korisniku (npr. upozorenje o nevremenu ili novi prelazak).
    Cuva se u bazi da bi ga korisnik video i kada nije bio prijavljen.
    """

    __tablename__ = "notifications"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    trail_id = db.Column(db.Integer, db.ForeignKey("trails.id", ondelete="SET NULL"), nullable=True)
    notification_type = db.Column(db.String(30), nullable=False)
    title = db.Column(db.String(150), nullable=False)
    message = db.Column(db.Text, nullable=False)
    is_read = db.Column(db.Boolean, nullable=False, default=False)
    created_at = db.Column(db.DateTime, nullable=False, default=utc_now)

    user = db.relationship("User", back_populates="notifications")
