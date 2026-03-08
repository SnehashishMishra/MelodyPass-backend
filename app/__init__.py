from flask import Flask
from flask_cors import CORS
from .config import Config
from .extensions import init_db
from .routes.auth_routes import auth_bp, seed_admin
from .routes.admin_routes import admin_bp
from .routes.organizer_routes import organizer_bp
from .routes.attendee_routes import attendee_bp
from .routes.event_routes import event_bp
from .routes.booking_routes import booking_bp
from .routes.dashboard_routes import dashboard_bp


def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    CORS(app)

    init_db(app)

    # 🔥 Seed default admin AFTER DB initializes
    with app.app_context():
        seed_admin()

    app.register_blueprint(auth_bp, url_prefix="/api/auth")
    app.register_blueprint(admin_bp, url_prefix="/api/admin")
    app.register_blueprint(organizer_bp, url_prefix="/api/organizer")
    app.register_blueprint(attendee_bp, url_prefix="/api/attendee")
    app.register_blueprint(event_bp, url_prefix="/api/events")
    app.register_blueprint(booking_bp, url_prefix="/api/bookings")
    app.register_blueprint(dashboard_bp, url_prefix="/api/dashboard")

    return app
