from flask import Blueprint, jsonify, current_app, request
from app.utils.decorators import token_required
from bson import ObjectId

dashboard_bp = Blueprint("dashboard", __name__)


# ADMIN DASHBOARD
@dashboard_bp.route("/admin", methods=["GET"])
@token_required(role="admin")
def admin_dashboard():

    db = current_app.db

    total_users = db.users.count_documents({"role": "attendee"})
    total_organizers = db.users.count_documents({"role": "organizer"})
    total_events = db.events.count_documents({})
    total_bookings = db.bookings.count_documents({})

    revenue_pipeline = [
        {
            "$group": {
                "_id": None,
                "total_revenue": {"$sum": "$total_amount"}
            }
        }
    ]

    revenue_data = list(db.bookings.aggregate(revenue_pipeline))
    total_revenue = revenue_data[0]["total_revenue"] if revenue_data else 0

    upcoming_events = db.events.count_documents({"status": "upcoming"})
    completed_events = db.events.count_documents({"status": "completed"})

    return jsonify({
        "total_users": total_users,
        "total_organizers": total_organizers,
        "total_events": total_events,
        "total_bookings": total_bookings,
        "total_revenue": total_revenue,
        "upcoming_events": upcoming_events,
        "completed_events": completed_events
    })


# ORGANIZER DASHBOARD
@dashboard_bp.route("/organizer", methods=["GET"])
@token_required(role="organizer")
def organizer_dashboard():

    db = current_app.db
    user = request.current_user

    events = list(db.events.find({"organizer_id": user["_id"]}))

    event_ids = [e["_id"] for e in events]

    booking_pipeline = [
    {
        "$match": {
            "event_id": {"$in": event_ids}
        }
    },
    {
        "$group": {
            "_id": "$event_id",
            "tickets_sold": {"$sum": {"$size": "$seat_ids"}},
            "revenue": {"$sum": "$total_amount"}
        }
    }
]

    booking_data = list(db.bookings.aggregate(booking_pipeline))

    total_revenue = sum(item["revenue"] for item in booking_data)
    total_tickets = sum(item["tickets_sold"] for item in booking_data)
    
    event_breakdown = []

    for item in booking_data:

        event = db.events.find_one({"_id": item["_id"]})

        event_breakdown.append({
            "event_id": str(item["_id"]),
            "event_title": event["title"] if event else "Unknown",
            "tickets_sold": item["tickets_sold"],
            "revenue": item["revenue"]
        })

    return jsonify({
        "my_events": len(events),
        "total_tickets_sold": total_tickets,
        "total_revenue": total_revenue,
        "event_breakdown": event_breakdown
    })
