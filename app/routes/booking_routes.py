from flask import Blueprint, request, jsonify, current_app, send_file
from app.utils.decorators import token_required
from bson import ObjectId
from datetime import datetime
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
def generate_booking_ref():
    random_part = ''.join(random.choices(string.ascii_uppercase + string.digits, k=5))
    return f"MP-2026-{random_part}"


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

    booking_ref = generate_booking_ref()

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

    db = current_app.db

    booking = db.bookings.find_one({
        "booking_ref": booking_ref,
        "user_id": request.current_user["_id"]
    })

    if not booking:
        return jsonify({"error": "Booking not found"}), 404

    event = db.events.find_one({"_id": booking["event_id"]})
    user = db.users.find_one({"_id": booking["user_id"]})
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
    c.setFillColor(HexColor("#5B2C6F"))
    c.rect(0, 0, width, height, fill=1)

    # ---- Border ----
    c.setStrokeColor(HexColor("#FFFFFF"))
    c.setLineWidth(3)
    c.rect(10, 10, width - 20, height - 20, fill=0)

    # ---- Event Title ----
    c.setFillColor(HexColor("#FFFFFF"))
    c.setFont("DejaVu", 22)
    c.drawString(25, height - 35, event["title"])

    # ---- Event Details ----
    c.setFont("DejaVu", 13)
    c.drawString(25, height - 60, f"Venue: {event.get('venue_name', 'N/A')}")
    c.drawString(25, height - 75, f"Date: {event['event_date']}")
    c.drawString(25, height - 90, f"Price: ₹ {booking['total_amount']}")
    c.drawString(25, height - 105, f"Name: {user['name']}")

    # ---- All Seats Block ----
    c.setFont("DejaVu", 12)
    c.drawString(25, height - 125, f"Seats: {seat_display}")

    # ---- QR Code ----
    qr_data = f"""
    MelodyPass Ticket
    Booking Ref: {booking_ref}
    Event: {event['title']}
    Name: {user['name']}
    Seats: {seat_display}
    """

    qr = qrcode.make(qr_data)
    qr_buffer = io.BytesIO()
    qr.save(qr_buffer, format="PNG")
    qr_buffer.seek(0)

    qr_image = ImageReader(qr_buffer)
    c.drawImage(qr_image, width - 110, 25, 80, 80)

    # ---- Footer ----
    c.setFont("DejaVu", 9)
    c.drawCentredString(width / 2, 20, "Please show this e-ticket at the entry gate.")

    c.showPage()
    c.save()

    buffer.seek(0)

    return send_file(
        buffer,
        as_attachment=True,
        download_name=f"{booking_ref}.pdf",
        mimetype="application/pdf"
    )
