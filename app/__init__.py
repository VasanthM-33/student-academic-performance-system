"""
Application factory.
Wires up the database, login manager, CSRF protection, and every route
blueprint (auth, student, faculty, coordinator).
"""

from flask import Flask, jsonify, render_template
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager
from flask_wtf import CSRFProtect

db = SQLAlchemy()
login_manager = LoginManager()
csrf = CSRFProtect()


def create_app():
    app = Flask(__name__)
    app.config.from_object("app.config.Config")

    db.init_app(app)
    login_manager.init_app(app)
    csrf.init_app(app)
    login_manager.login_view = "auth.login"
    login_manager.login_message = "Please log in to access that page."
    login_manager.login_message_category = "error"

    with app.app_context():
        from app import models  # noqa: F401

        from app.routes.auth import auth_bp
        from app.routes.student import student_bp
        from app.routes.faculty import faculty_bp
        from app.routes.coordinator import coordinator_bp

        app.register_blueprint(auth_bp)
        app.register_blueprint(student_bp)
        app.register_blueprint(faculty_bp)
        app.register_blueprint(coordinator_bp)

    @app.route("/")
    def index():
        from flask_login import current_user
        from flask import redirect, url_for
        if current_user.is_authenticated:
            if current_user.role == "student":
                return redirect(url_for("student.dashboard"))
            if current_user.role == "faculty":
                return redirect(url_for("faculty.dashboard"))
            if current_user.role == "coordinator":
                return redirect(url_for("coordinator.dashboard"))
        return redirect(url_for("auth.login"))

    @app.route("/api/health")
    def health_check():
        return jsonify({"success": True, "message": "Server is running."})

    @login_manager.user_loader
    def load_user(user_id):
        from app.models.user import User
        return User.query.get(int(user_id))

    # --- Centralized error handling: the app must never show a raw crash page ---
    @app.errorhandler(403)
    def forbidden(e):
        return render_template("errors.html", code=403, message="You don't have permission to view this page."), 403

    @app.errorhandler(404)
    def not_found(e):
        return render_template("errors.html", code=404, message="That page could not be found."), 404

    @app.errorhandler(500)
    def server_error(e):
        db.session.rollback()
        return render_template("errors.html", code=500, message="Something went wrong on our end."), 500

    return app
