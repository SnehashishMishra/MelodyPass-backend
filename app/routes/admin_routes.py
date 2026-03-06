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


# Category Management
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

# Getet all organizers
@admin_bp.route("/organizers/all", methods=["GET"])
@token_required(role="admin")
def get_all_organizers():

    organizers = list(current_app.db.users.find({"role": "organizer"}))

    for o in organizers:
        o["_id"] = str(o["_id"])

    return jsonify(organizers)


# Get all attendees
@admin_bp.route("/attendees", methods=["GET"])
@token_required(role="admin")
def get_all_attendees():

    attendees = list(current_app.db.users.find({"role": "attendee"}))

    for a in attendees:
        a["_id"] = str(a["_id"])

    return jsonify(attendees)


# Admin get all reviews
@admin_bp.route("/reviews", methods=["GET"])
@token_required(role="admin")
def get_all_reviews():

    db = current_app.db

    reviews = list(db.reviews.find())

    result = []

    for r in reviews:

        event = db.events.find_one({"_id": r["event_id"]})
        user = db.users.find_one({"_id": r["user_id"]})

        result.append({
            "review_id": str(r["_id"]),
            "event_title": event["title"],
            "user_name": user["name"],
            "rating": r["rating"],
            "comment": r["comment"],
            "created_at": r["created_at"]
        })

    return jsonify(result)

# Admin get all events
@admin_bp.route("/events", methods=["GET"])
@token_required(role="admin")
def get_all_events():

    events = list(current_app.db.events.find())

    result = []

    for e in events:

        venue = current_app.db.venues.find_one({"_id": e["venue_id"]})
        category = current_app.db.categories.find_one({"_id": e["category_id"]})

        result.append({
            "_id": str(e["_id"]),
            "title": e["title"],
            "event_date": e["event_date"],
            "ticket_price": e["ticket_price"],
            "venue": venue["name"] if venue else "Unknown",
            "category": category["name"] if category else "Unknown"
        })

    return jsonify(result)
