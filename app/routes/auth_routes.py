from flask import Blueprint, request, jsonify
from bson import ObjectId
from flask import current_app
from app.utils.security import hash_password, verify_password, generate_token

auth_bp = Blueprint("auth", __name__)


def seed_admin():
    db = current_app.db
    admin = db.users.find_one({"username": "admin"})
    if not admin:
        db.users.insert_one({
            "name": "System Admin",
            "username": "admin",
            "email": "admin@melodypass.com",
            "password": hash_password("admin"),
            "role": "admin",
            "status": "approved"
        })


@auth_bp.route("/register", methods=["POST"])
def register():
    data = request.json

    if current_app.db.users.find_one({"username": data["username"]}):
        return jsonify({"error": "Username already exists"}), 400

    role = data.get("role", "attendee")

    user = {
        "name": data["name"],
        "username": data["username"],
        "email": data["email"],
        "password": hash_password(data["password"]),
        "role": role,
        "status": "pending" if role == "organizer" else "approved"
    }

    current_app.db.users.insert_one(user)

    return jsonify({"message": "Registered successfully"}), 201


@auth_bp.route("/login", methods=["POST"])
def login():
    data = request.json

    user = current_app.db.users.find_one({"username": data["username"]})

    if not user:
        return jsonify({"error": "Invalid credentials"}), 401

    if not verify_password(data["password"], user["password"]):
        return jsonify({"error": "Invalid credentials"}), 401

    if user["status"] != "approved":
        return jsonify({"error": "Account not approved"}), 403

    token = generate_token(user)

    return jsonify({
        "token": token,
        "role": user["role"],
        "username": user["username"]
    })

