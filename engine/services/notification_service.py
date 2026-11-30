"""
Obavestenja korisnicima: cuvaju se u bazi (lista obavestenja / zvonce)
i istovremeno salju u realnom vremenu preko WebSocket-a.
"""
from marshmallow import fields

from config import db, ma
from model import Notification
from services import realtime


class NotificationSchema(ma.Schema):
    id = fields.Integer()
    notification_type = fields.String()
    title = fields.String()
    message = fields.String()
    trail_id = fields.Integer(allow_none=True)
    is_read = fields.Boolean()
    created_at = fields.DateTime()


def notify(user_ids, notification_type, title, message, trail_id=None):
    """Upisuje obavestenje za svakog korisnika i salje ga onima koji su trenutno povezani."""
    user_ids = sorted(set(user_ids))
    if not user_ids:
        return []
    created = [Notification(user_id=uid, notification_type=notification_type, title=title,
                            message=message, trail_id=trail_id) for uid in user_ids]
    db.session.add_all(created)
    db.session.commit()

    schema = NotificationSchema()
    for notification in created:
        realtime.publish("notification", schema.dump(notification), user_ids=[notification.user_id])
    return created
