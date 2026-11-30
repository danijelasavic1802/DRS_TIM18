from marshmallow import fields

from config import db, ma
from model.enums import RoleRequestStatus, utc_now


class RoleRequest(db.Model):
    """Zahtev planinara da dobije ulogu autora (odobrava/odbija administrator)."""

    __tablename__ = "role_requests"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    status = db.Column(db.String(20), nullable=False, default=RoleRequestStatus.NA_CEKANJU)
    rejection_reason = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, nullable=False, default=utc_now)
    decided_at = db.Column(db.DateTime, nullable=True)

    user = db.relationship("User", back_populates="role_requests")


class RoleRequestSchema(ma.Schema):
    id = fields.Integer()
    status = fields.String()
    rejection_reason = fields.String(allow_none=True)
    created_at = fields.DateTime()
    decided_at = fields.DateTime(allow_none=True)
    user = fields.Nested("UserBasicSchema")
