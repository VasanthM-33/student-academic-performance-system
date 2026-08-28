from datetime import datetime
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash

from app import db

VALID_ROLES = ("student", "faculty", "coordinator")


class User(UserMixin, db.Model):
    """
    Login account for every person in the system.
    role decides which dashboard/pages/APIs a user can access.
    """

    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False)  # student / faculty / coordinator
    register_number = db.Column(db.String(30), unique=True, nullable=True)  # only for students
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    # Relationships to the role-specific profile tables (set up in later phases' routes)
    student_profile = db.relationship(
        "Student", backref="user", uselist=False, cascade="all, delete-orphan"
    )
    faculty_profile = db.relationship(
        "Faculty", backref="user", uselist=False, cascade="all, delete-orphan"
    )

    def set_password(self, raw_password):
        self.password_hash = generate_password_hash(raw_password)

    def check_password(self, raw_password):
        return check_password_hash(self.password_hash, raw_password)

    def __repr__(self):
        return f"<User {self.email} ({self.role})>"
