"""Komentari na stazama. Autor staze dobija imejl za svaki novi komentar."""
from flask import Blueprint, jsonify, request
from flask_jwt_extended import current_user, jwt_required
from marshmallow import fields

from config import db, ma
from model import Comment, Trail, UserBasicSchema
from model.enums import Role
from schemas.trail import CommentSchema
from services import email_templates, image_service
from services.email_service import send_email_async

bp = Blueprint("comments", __name__, url_prefix="/api/trails")


class CommentOutSchema(ma.Schema):
    id = fields.Integer()
    trail_id = fields.Integer()
    title = fields.String()
    text = fields.String()
    image = fields.String(allow_none=True)
    created_at = fields.DateTime()
    user = fields.Nested(UserBasicSchema(only=("id", "first_name", "last_name", "profile_image", "role")))


@bp.route("/<int:trail_id>/comments", methods=["GET"])
@jwt_required()
def list_comments(trail_id):
    if db.session.get(Trail, trail_id) is None:
        return jsonify({"message": "Staza nije pronađena."}), 404
    comments = (Comment.query.filter_by(trail_id=trail_id)
                .order_by(Comment.created_at.desc(), Comment.id.desc()).all())
    return jsonify(CommentOutSchema(many=True).dump(comments)), 200


@bp.route("/<int:trail_id>/comments", methods=["POST"])
@jwt_required()
def add_comment(trail_id):
    trail = db.session.get(Trail, trail_id)
    if trail is None:
        return jsonify({"message": "Staza nije pronađena."}), 404

    data = CommentSchema().load(request.form.to_dict())
    image_file = request.files.get("image")
    image_path = image_service.save_image(image_file, "comments") if image_file and image_file.filename else None

    comment = Comment(trail_id=trail.id, user_id=current_user.id, image=image_path, **data)
    db.session.add(comment)
    db.session.commit()

    # Imejl autoru staze (u zasebnom procesu) - osim ako je sam autor komentarisao
    if trail.author_id != current_user.id:
        commenter = "%s %s" % (current_user.first_name, current_user.last_name)
        subject, text, html = email_templates.new_comment(
            trail.author.first_name, commenter, trail.name, comment.title, comment.text)
        send_email_async(trail.author.email, subject, text, html)

    return jsonify({"message": "Komentar je objavljen.", "comment": CommentOutSchema().dump(comment)}), 201


@bp.route("/<int:trail_id>/comments/<int:comment_id>", methods=["DELETE"])
@jwt_required()
def delete_comment(trail_id, comment_id):
    comment = Comment.query.filter_by(id=comment_id, trail_id=trail_id).first()
    if comment is None:
        return jsonify({"message": "Komentar nije pronađen."}), 404
    if comment.user_id != current_user.id and current_user.role != Role.ADMIN:
        return jsonify({"message": "Možete obrisati samo svoj komentar."}), 403

    image_path = comment.image
    db.session.delete(comment)
    db.session.commit()
    image_service.delete_image(image_path)
    return jsonify({"message": "Komentar je obrisan."}), 200
