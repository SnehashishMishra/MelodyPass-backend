from flask import Blueprint, request, jsonify, current_app
from app.utils.decorators import token_required
from bson import ObjectId
from datetime import datetime
from string import ascii_uppercase
event_bp = Blueprint("events", __name__)

# Create Event
@event_bp.route("/", methods=["POST"])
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


#GET Events with auto status update
@event_bp.route("/", methods=["GET"])
def get_events():
    now = datetime.utcnow()

    events = list(current_app.db.events.find())

    for e in events:

        # AUTO STATUS UPDATE
        if e["event_date"] < now:
            current_app.db.events.update_one(
                {"_id": e["_id"]},
                {"$set": {"status": "completed"}}
            )
            e["status"] = "completed"

        elif (e["event_date"] - now).days <= 2:
            current_app.db.events.update_one(
                {"_id": e["_id"]},
                {"$set": {"status": "booking_closed"}}
            )
            e["status"] = "booking_closed"

        e["_id"] = str(e["_id"])
        e["venue_id"] = str(e["venue_id"])
        e["category_id"] = str(e["category_id"])
        e["organizer_id"] = str(e["organizer_id"])

    return jsonify(events)

# Get Seats for Event
@event_bp.route("/<event_id>/seats", methods=["GET"])
def get_seats(event_id):
    db = current_app.db

    seats = list(db.seats.find({"event_id": ObjectId(event_id)}))

    for s in seats:
        s["_id"] = str(s["_id"])
        s["event_id"] = str(s["event_id"])

    return jsonify(seats)


# Delete Event
@event_bp.route("/<id>", methods=["DELETE"])
@token_required(role="organizer")
def delete_event(id):
    user = request.current_user

    event = current_app.db.events.find_one({"_id": ObjectId(id)})

    if not event:
        return jsonify({"error": "Event not found"}), 404

    if event["organizer_id"] != user["_id"]:
        return jsonify({"error": "Unauthorized"}), 403

    current_app.db.events.delete_one({"_id": ObjectId(id)})

    return jsonify({"message": "Event deleted"})

