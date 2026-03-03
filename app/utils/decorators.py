import jwt
from functools import wraps
from flask import request, jsonify, current_app
from bson import ObjectId
from flask import current_app


def token_required(role=None):
    def decorator(f):
        @wraps(f)
        def wrapper(*args, **kwargs):
            token = request.headers.get("Authorization")

            if not token:
                return jsonify({"error": "Token missing"}), 401

            try:
                token = token.split(" ")[1]
                data = jwt.decode(
                    token,
                    current_app.config["SECRET_KEY"],
                    algorithms=["HS256"]
                )

                user = current_app.db.users.find_one({"_id": ObjectId(data["user_id"])})

                if not user:
                    return jsonify({"error": "User not found"}), 404

                if role and user["role"] != role:
                    return jsonify({"error": "Unauthorized"}), 403

                request.current_user = user

            except Exception:
                return jsonify({"error": "Invalid or expired token"}), 401

            return f(*args, **kwargs)

        return wrapper
    return decorator