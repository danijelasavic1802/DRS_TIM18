"""
Uvoz svih modela na jednom mestu, kako bi SQLAlchemy znao za sve tabele
pre poziva db.create_all().
"""
from model.user import User, UserSchema, UserBasicSchema
from model.role_request import RoleRequest, RoleRequestSchema
from model.trail import Trail, TrailStep
from model.interaction import Rating, Favorite, TrailFollow, Comment
from model.hike_log import HikeLog
from model.notification import Notification

__all__ = [
    "User", "UserSchema", "UserBasicSchema", "RoleRequest", "RoleRequestSchema", "Trail", "TrailStep", "Rating",
    "Favorite", "TrailFollow", "Comment", "HikeLog", "Notification",
]
