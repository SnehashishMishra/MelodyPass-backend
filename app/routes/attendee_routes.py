from flask import Blueprint, request, jsonify, current_app
from app.utils.decorators import token_required
from bson import ObjectId
from datetime import datetime

attendee_bp = Blueprint("attendee", __name__)

# Leave review for an event
@attendee_bp.route("/review", methods=["POST"])
@token_required(role="attendee")
def leave_review():

    data = request.json
    user = request.current_user
    db = current_app.db

    event_id = ObjectId(data["event_id"])

    existing = db.reviews.find_one({
        "user_id": user["_id"],
        "event_id": event_id
    })

    if existing:
        return jsonify({"error": "Review already submitted"}), 400

    review = {
        "user_id": user["_id"],
        "event_id": event_id,
        "rating": data["rating"],
        "comment": data["comment"],
        "created_at": datetime.utcnow()
    }

    db.reviews.insert_one(review)

    return jsonify({"message": "Review submitted"})

# Get all reviews given by attendee
@attendee_bp.route("/reviews", methods=["GET"])
@token_required(role="attendee")
def get_my_reviews():

    db = current_app.db
    user = request.current_user

    reviews = list(db.reviews.find({
        "user_id": user["_id"]
    }).sort("created_at", -1))

    result = []

    for r in reviews:

        event = db.events.find_one({"_id": r["event_id"]})

        result.append({
            "review_id": str(r["_id"]),
            "event_id": str(r["event_id"]),
            "event_title": event["title"] if event else "Unknown",
            "rating": r["rating"],
            "comment": r["comment"],
            "created_at": r["created_at"]
        })

    return jsonify(result)

# Attendee past bookings + reviews
# @attendee_bp.route("/history", methods=["GET"])
# @token_required(role="attendee")
# def attendee_history():

#     db = current_app.db
#     user = request.current_user

#     bookings = list(db.bookings.find({"user_id": user["_id"]}))

#     history = []

#     for b in bookings:

#         event = db.events.find_one({"_id": b["event_id"]})

#         review = db.reviews.find_one({
#             "event_id": b["event_id"],
#             "user_id": user["_id"]
#         })

#         history.append({
#             "booking_ref": b["booking_ref"],
#             "event_title": event["title"],
#             "event_date": event["event_date"],
#             "total_paid": b["total_amount"],
#             "review_given": True if review else False,
#             "rating": review["rating"] if review else None,
#             "comment": review["comment"] if review else None
#         })

#     return jsonify(history)

# Get attendee bookings
@attendee_bp.route("/bookings", methods=["GET"])
@token_required(role="attendee")
def get_my_bookings():

    db = current_app.db
    user = request.current_user

    bookings = list(db.bookings.find({
        "user_id": user["_id"]
    }))

    result = []

    for b in bookings:

        event = db.events.find_one({"_id": b["event_id"]})

        review = db.reviews.find_one({
            "user_id": user["_id"],
            "event_id": b["event_id"]
        })

        result.append({
            "event_id": str(b["event_id"]),
            "booking_ref": b["booking_ref"],
            "event_title": event["title"] if event else "Unknown",
            "event_date": event["event_date"],
            "amount": b["total_amount"],
            "seats": len(b["seat_ids"]),
            "reviewed": True if review else False
        })

    return jsonify(result)

# Attendee dashboard summary
@attendee_bp.route("/dashboard", methods=["GET"])
@token_required(role="attendee")
def attendee_dashboard():

    db = current_app.db
    user = request.current_user

    bookings = list(db.bookings.find({"user_id": user["_id"]}))

    total_spent = sum(b["total_amount"] for b in bookings)
    tickets = sum(len(b["seat_ids"]) for b in bookings)

    reviews = db.reviews.count_documents({"user_id": user["_id"]})

    # Event wise breakdown
    event_stats = []

    for b in bookings:

        event = db.events.find_one({"_id": b["event_id"]})

        if not event:
            continue

        event_stats.append({
            "event_title": event["title"],
            "tickets": len(b["seat_ids"]),
            "amount": b["total_amount"],
            "status": event["status"]
        })

    return jsonify({
        "events_attended": len(bookings),
        "tickets_purchased": tickets,
        "total_spent": total_spent,
        "reviews_given": reviews,
        "event_stats": event_stats,
    })
    
# Get attendee tickets
@attendee_bp.route("/tickets", methods=["GET"])
@token_required(role="attendee")
def get_my_tickets():

    db = current_app.db
    user = request.current_user

    bookings = list(db.bookings.find({
        "user_id": user["_id"]
    }))

    result = []

    for b in bookings:

        event = db.events.find_one({"_id": b["event_id"]})
        venue = db.venues.find_one({"_id": event["venue_id"]}) if event else None

        result.append({
            "booking_ref": b["booking_ref"],
            "event_title": event["title"] if event else "Unknown",
            "event_date": event["event_date"] if event else None,
            "venue": venue["name"] if venue else "Unknown",
            "amount": b["total_amount"],
            "seats": len(b["seat_ids"])
        })

    return jsonify(result)

