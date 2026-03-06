import uuid

from flask import Blueprint, request, jsonify, current_app, send_file
from app.utils.decorators import token_required
from bson import ObjectId
from datetime import datetime, timedelta
import random
import string
import qrcode
import io
import os

from reportlab.pdfgen import canvas
from reportlab.lib.colors import HexColor
from reportlab.lib.units import mm
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfbase import pdfmetrics
from reportlab.lib.utils import ImageReader

booking_bp = Blueprint("bookings", __name__)

# Generate Unique Booking Reference Helper Function
# def generate_booking_ref():
#     random_part = ''.join(random.choices(string.ascii_uppercase + string.digits, k=5))
#     return f"MP-2026-{random_part}"

import uuid
from flask import current_app

def generate_booking_ref(event_date):

    db = current_app.db

    year = event_date.year % 100
    month = event_date.month

    while True:

        random_part = uuid.uuid4().hex[:6].upper()

        ref = f"MP{year:02d}-{month:02d}-{random_part}"

        exists = db.bookings.find_one({
            "booking_ref": ref
        })

        if not exists:
            return ref

# Book Ticket
@booking_bp.route("/", methods=["POST"])
@token_required(role="attendee")
def book_ticket():
    data = request.json
    user = request.current_user
    db = current_app.db

    event_id = ObjectId(data["event_id"])
    selected_seats = data["seats"]

    event = db.events.find_one({"_id": event_id})
    if not event:
        return jsonify({"error": "Event not found"}), 404

    if event["status"] != "upcoming":
        return jsonify({"error": "Booking closed"}), 400

    seats = list(db.seats.find({
        "_id": {"$in": [ObjectId(s) for s in selected_seats]},
        "status": "available"
    }))

    if len(seats) != len(selected_seats):
        return jsonify({"error": "Some seats already booked"}), 400

    total_amount = event["ticket_price"] * len(seats)

    booking_ref = generate_booking_ref(event["event_date"])

    booking = {
        "booking_ref": booking_ref,
        "user_id": user["_id"],
        "event_id": event_id,
        "seat_ids": [s["_id"] for s in seats],
        "total_amount": total_amount,
        "payment_status": "paid",
        "booking_date": datetime.utcnow()
    }

    db.bookings.insert_one(booking)

    db.seats.update_many(
        {"_id": {"$in": [s["_id"] for s in seats]}},
        {"$set": {"status": "booked"}}
    )

    return jsonify({
        "message": "Payment successful",
        "booking_ref": booking_ref
    }), 201


# Download Ticket (PDF with QR)
@booking_bp.route("/ticket/<booking_ref>", methods=["GET"])
@token_required(role="attendee")
def download_ticket(booking_ref):

    frontend = current_app.config["FRONTEND_URL"]

    db = current_app.db

    booking = db.bookings.find_one({
        "booking_ref": booking_ref,
        "user_id": request.current_user["_id"]
    })

    if not booking:
        return jsonify({"error": "Booking not found"}), 404

    event = db.events.find_one({"_id": booking["event_id"]})
    user = db.users.find_one({"_id": booking["user_id"]})

    venue = db.venues.find_one({"_id": event["venue_id"]})
    category = db.categories.find_one({"_id": event["category_id"]})
    
    venue_name = venue["name"] if venue else "Unknown Venue"
    location_name = venue["location"] if venue else "Unknown Location"
    category_name = category["name"] if category else "Unknown Category"

    seats = list(db.seats.find({"_id": {"$in": booking["seat_ids"]}}))

    # ---- Format ALL seats ----
    seat_lines = []
    for seat in seats:
        seat_lines.append(f"{seat['gate']}-{seat['row']}-{seat['seat_number']}")

    seat_display = ", ".join(seat_lines)

    # ---- PDF Setup ----
    buffer = io.BytesIO()
    width = 220 * mm
    height = 90 * mm

    c = canvas.Canvas(buffer, pagesize=(width, height))

    # ---- Register Unicode Font ----
    # ---- Absolute Font Path Fix ----
    base_dir = os.path.dirname(os.path.abspath(__file__))
    project_root = os.path.dirname(os.path.dirname(base_dir))
    font_path = os.path.join(project_root, "app", "fonts", "DejaVuSans.ttf")

    pdfmetrics.registerFont(TTFont("DejaVu", font_path))

    # ---- Background ----
    c.setFillColor(HexColor("#1F1F2E"))
    c.rect(0, 0, width, height, fill=1)

    # ---- Border ----
    c.setStrokeColor(HexColor("#7C3AED"))
    c.setLineWidth(3)
    c.rect(10, 10, width - 20, height - 20)

    # ---- Title ----
    c.setFillColor(HexColor("#FFFFFF"))
    c.setFont("DejaVu", 22)
    c.drawCentredString(width / 2, height - 35, event["title"])

    # ---- Category ----
    c.setFont("DejaVu", 12)
    c.drawCentredString(width / 2, height - 55, f"Category: {category_name}")

    # ---- Left Info Block ----
    c.setFont("DejaVu", 13)

    c.drawString(25, height - 80, f"Venue: {venue_name}")
    c.drawString(25, height - 100, f"Location: {location_name}")
    c.drawString(25, height - 120, f"Date: {event['event_date']}")
    c.drawString(25, height - 150, f"Name: {user['name']}")

    # ---- Seats ----
    c.setFont("DejaVu", 12)
    c.drawString(25, height - 170, f"Seats: {seat_display}")

    # ---- Price ----
    c.setFont("DejaVu", 13)
    c.drawString(25, height - 190, f"Total Paid: ₹ {booking['total_amount']}")

    # ---- Booking Ref ----
    c.setFont("DejaVu", 10)
    c.drawString(25, height - 210, f"Booking Ref: {booking_ref}")

    # ---- QR Code Generation ----
    
    # qr_data = f"""
    # MelodyPass Ticket
    # Booking Ref: {booking_ref}
    # Event: {event['title']}
    # Name: {user['name']}
    # Seats: {seat_display}
    # """
    # New qr code is not just the text but a url to verify the ticket
    
    qr_data = f"{frontend}/verify/{booking_ref}"

    qr = qrcode.make(qr_data)

    qr_buffer = io.BytesIO()
    qr.save(qr_buffer, format="PNG")
    qr_buffer.seek(0)

    qr_image = ImageReader(qr_buffer)

    c.drawImage(qr_image, width - 110, 30, 80, 80)

    # ---- Footer ----
    c.setFont("DejaVu", 9)
    c.drawCentredString(
        width / 2,
        20,
        "Please present this ticket QR code at the entry gate."
    )

    c.showPage()
    c.save()

    buffer.seek(0)

    return send_file(
        buffer,
        as_attachment=True,
        download_name=f"{booking_ref}.pdf",
        mimetype="application/pdf"
    )

# Verify Ticket
@booking_bp.route("/verify/<booking_ref>", methods=["GET"])
def verify_ticket(booking_ref):

    db = current_app.db

    booking = db.bookings.find_one({
        "booking_ref": booking_ref
    })

    if not booking:
        return jsonify({
            "valid": False,
            "message": "Invalid ticket"
        }), 404

    event = db.events.find_one({"_id": booking["event_id"]})
    user = db.users.find_one({"_id": booking["user_id"]})

    seats = list(db.seats.find({
        "_id": {"$in": booking["seat_ids"]}
    }))

    seat_list = [
        f"{s['gate']}-{s['row']}-{s['seat_number']}"
        for s in seats
    ]

    return jsonify({
        "valid": True,
        "booking_ref": booking["booking_ref"],
        "event": event["title"],
        "name": user["name"],
        "seats": seat_list,
        "amount": booking["total_amount"],
        "event_date": event["event_date"]
    })



# Lock Seats (5 minutes)
@booking_bp.route("/lock", methods=["POST"])
@token_required(role="attendee")
def lock_seats():

    data = request.json
    db = current_app.db
    user = request.current_user

    event_id = ObjectId(data["event_id"])
    seat_ids = [ObjectId(s) for s in data["seats"]]

    now = datetime.utcnow()

    # Ensure seats belong to this event
    seats = list(db.seats.find({
        "_id": {"$in": seat_ids},
        "event_id": event_id,
        "$or": [
            {"status": "available"},
            {"locked_until": {"$lt": now}}
        ]
    }))

    if len(seats) != len(seat_ids):
        return jsonify({"error": "Some seats already locked"}), 400

    lock_until = now + timedelta(minutes=1)

    db.seats.update_many(
        {
            "_id": {"$in": seat_ids},
            "event_id": event_id
        },
        {
            "$set": {
                "status": "locked",
                "locked_by": user["_id"],
                "locked_until": lock_until
            }
        }
    )

    return jsonify({
        "message": "Seats locked for 1 minutes",
        "expires_at": lock_until
    }), 200


# Release seat lock when user cancels or lock expires
@booking_bp.route("/unlock", methods=["POST"])
@token_required(role="attendee")
def unlock_seats():

    data = request.json
    db = current_app.db
    user = request.current_user

    seat_ids = [ObjectId(s) for s in data["seats"]]

    db.seats.update_many(
        {
            "_id": {"$in": seat_ids},
            "locked_by": user["_id"]
        },
        {
            "$set": {
                "status": "available"
            },
            "$unset": {
                "locked_by": "",
                "locked_until": ""
            }
        }
    )

    return jsonify({"message": "Seats unlocked"})
