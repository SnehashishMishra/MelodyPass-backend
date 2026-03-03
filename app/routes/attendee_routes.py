from flask import Blueprint, request, jsonify, current_app
from app.utils.decorators import token_required
from bson import ObjectId
from datetime import datetime

attendee_bp = Blueprint("attendee", __name__)


@attendee_bp.route("/review", methods=["POST"])
@token_required(role="attendee")
def leave_review():
    data = request.json
    user = request.current_user

    review = {
        "user_id": user["_id"],
        "event_id": ObjectId(data["event_id"]),
        "rating": data["rating"],
        "comment": data["comment"],
        "created_at": datetime.utcnow()
    }

    current_app.db.reviews.insert_one(review)

    return jsonify({"message": "Review submitted"})