from flask import Blueprint, jsonify, request
from flask import current_app
from app.utils.decorators import token_required
from bson import ObjectId
from datetime import datetime

admin_bp = Blueprint("admin", __name__)


# Admin get pending organizers
@admin_bp.route("/organizers")
@token_required(role="admin")
def get_pending_organizers():
    organizers = list(current_app.db.users.find({"role": "organizer", "status": "pending"}))
    for org in organizers:
        org["_id"] = str(org["_id"])
    return jsonify(organizers)


# Admin approve organizer
@admin_bp.route("/approve/<id>", methods=["PUT"])
@token_required(role="admin")
def approve_organizer(id):
    current_app.db.users.update_one(
        {"_id": ObjectId(id)},
        {"$set": {"status": "approved"}}
    )
    return jsonify({"message": "Organizer approved"})


# Admin reject organizer
@admin_bp.route("/categories", methods=["POST"])
@token_required(role="admin")
def add_category():
    data = request.json

    category = {
        "name": data["name"],
        "created_at": datetime.utcnow()
    }

    current_app.db.categories.insert_one(category)

    return jsonify({"message": "Category added"}), 201


# Admin get categories
@admin_bp.route("/categories", methods=["GET"])
@token_required(role="admin")
def get_categories():
    categories = list(current_app.db.categories.find())
    for c in categories:
        c["_id"] = str(c["_id"])
    return jsonify(categories)


# Admin add venue
@admin_bp.route("/venues", methods=["POST"])
@token_required(role="admin")
def add_venue():
    data = request.json

    venue = {
        "name": data["name"],
        "location": data["location"],
        "total_seats": data["total_seats"],
        "created_at": datetime.utcnow()
    }

    current_app.db.venues.insert_one(venue)

    return jsonify({"message": "Venue added"}), 201


# Admin get venues
@admin_bp.route("/venues", methods=["GET"])
@token_required(role="admin")
def get_venues():
    venues = list(current_app.db.venues.find())
    for v in venues:
        v["_id"] = str(v["_id"])
    return jsonify(venues)


# Admin delete event
@admin_bp.route("/event/<id>", methods=["DELETE"])
@token_required(role="admin")
def admin_delete_event(id):
    current_app.db.events.delete_one({"_id": ObjectId(id)})
    return jsonify({"message": "Event deleted by admin"})


# Admin delete organizer or attendee
@admin_bp.route("/user/<id>", methods=["DELETE"])
@token_required(role="admin")
def delete_user(id):
    current_app.db.users.delete_one({"_id": ObjectId(id)})
    return jsonify({"message": "User deleted"})


# Delete categories
@admin_bp.route("/category/<id>", methods=["DELETE"])
@token_required(role="admin")
def delete_category(id):
    current_app.db.categories.delete_one({"_id": ObjectId(id)})
    return jsonify({"message": "Category deleted"})

