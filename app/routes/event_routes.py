from flask import Blueprint, request, jsonify, current_app
from app.utils.decorators import token_required
from bson import ObjectId
from datetime import datetime
from string import ascii_uppercase
event_bp = Blueprint("events", __name__)

# Create Event
@event_bp.route("/", methods=["POST"], strict_slashes=False)
@token_required(role="organizer")
def create_event():
    data = request.json
    user = request.current_user
    db = current_app.db

    venue = db.venues.find_one({"_id": ObjectId(data["venue_id"])})
    if not venue:
        return jsonify({"error": "Venue not found"}), 404

    event = {
        "title": data["title"],
        "description": data["description"],
        "category_id": ObjectId(data["category_id"]),
        "venue_id": ObjectId(data["venue_id"]),
        "organizer_id": user["_id"],
        "event_date": datetime.strptime(data["event_date"], "%Y-%m-%d"),
        "ticket_price": data["ticket_price"],
        "status": "upcoming",
        "created_at": datetime.utcnow()
    }

    result = db.events.insert_one(event)
    event_id = result.inserted_id

    # 🎟 Generate Seat Map
    gates = ["A", "B", "C", "D"]
    rows = 10
    seats_per_row = 20

    seat_bulk = []

    for gate in gates:
        for row in range(1, rows + 1):
            for seat in range(1, seats_per_row + 1):
                seat_bulk.append({
                    "event_id": event_id,
                    "gate": gate,
                    "row": row,
                    "seat_number": seat,
                    "status": "available"
                })

    db.seats.insert_many(seat_bulk)

    return jsonify({"message": "Event created with seat map"}), 201


# GET Events with venue and category info
@event_bp.route("/", methods=["GET"])
def get_events():

    db = current_app.db
    now = datetime.utcnow()

    events = list(db.events.find())

    result = []

    for e in events:

        # AUTO STATUS UPDATE
        if e["event_date"] < now:
            db.events.update_one(
                {"_id": e["_id"]},
                {"$set": {"status": "completed"}}
            )
            e["status"] = "completed"

        elif (e["event_date"] - now).days <= 2:
            db.events.update_one(
                {"_id": e["_id"]},
                {"$set": {"status": "booking_closed"}}
            )
            e["status"] = "booking_closed"

        venue = db.venues.find_one({"_id": e["venue_id"]})
        category = db.categories.find_one({"_id": e["category_id"]})

        result.append({
            "_id": str(e["_id"]),
            "title": e["title"],
            "event_date": e["event_date"],
            "ticket_price": e["ticket_price"],
            "status": e["status"],
            "venue": venue["name"] if venue else "Unknown",
            "category": category["name"] if category else "Unknown"
        })

    return jsonify(result)

# Get Event Details with venue and category info
@event_bp.route("/<event_id>/seats", methods=["GET"])
def get_seats(event_id):

    db = current_app.db
    now = datetime.utcnow()

    # release expired locks
    db.seats.update_many(
        {
            "event_id": ObjectId(event_id),
            "status": "locked",
            "locked_until": {"$lt": now}
        },
        {
            "$set": {"status": "available"},
            "$unset": {"locked_by": "", "locked_until": ""}
        }
    )

    seats = list(db.seats.find({"event_id": ObjectId(event_id)}))

    for s in seats:
        s["_id"] = str(s["_id"])
        s["event_id"] = str(s["event_id"])

    return jsonify(seats)


# Delete Organizer's Own Event
@event_bp.route("/<id>", methods=["DELETE"])
@token_required(role="organizer")
def delete_event(id):

    db = current_app.db
    user = request.current_user

    try:
        event_id = ObjectId(id)
    except:
        return jsonify({"error": "Invalid event id"}), 400

    result = db.events.delete_one({
        "_id": event_id,
        "organizer_id": user["_id"]
    })

    if result.deleted_count == 0:
        return jsonify({"error": "Unauthorized or event not found"}), 403

    return jsonify({"message": "Event deleted successfully"})


# Get Organizer's Own Events
@event_bp.route("/my-events", methods=["GET"])
@token_required(role="organizer")
def get_my_events():

    db = current_app.db
    user = request.current_user

    events = list(db.events.find({
        "organizer_id": user["_id"]
    }))

    for e in events:
        e["_id"] = str(e["_id"])
        e["venue_id"] = str(e["venue_id"])
        e["category_id"] = str(e["category_id"])
        e["organizer_id"] = str(e["organizer_id"])

    return jsonify(events)


# Get all categories (public)
@event_bp.route("/categories", methods=["GET"])
def get_all_categories():

    categories = list(current_app.db.categories.find())

    for c in categories:
        c["_id"] = str(c["_id"])

    return jsonify(categories)



# Get all venues (public)
@event_bp.route("/venues", methods=["GET"])
def get_all_venues():

    venues = list(current_app.db.venues.find())

    for v in venues:
        v["_id"] = str(v["_id"])

    return jsonify(venues)


# Organizer get reviews of their events
@event_bp.route("/reviews", methods=["GET"])
@token_required(role="organizer")
def organizer_reviews():

    db = current_app.db
    user = request.current_user

    # Get organizer events
    events = list(db.events.find({"organizer_id": user["_id"]}))

    event_ids = [e["_id"] for e in events]

    reviews = list(db.reviews.find({
        "event_id": {"$in": event_ids}
    }))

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
