from app import db

# Join table: which subjects a faculty member teaches (many-to-many)
faculty_subjects = db.Table(
    "faculty_subjects",
    db.Column("faculty_id", db.Integer, db.ForeignKey("faculty.id"), primary_key=True),
    db.Column("subject_id", db.Integer, db.ForeignKey("subjects.id"), primary_key=True),
)


class Faculty(db.Model):
    """Extra details for a user whose role is 'faculty'."""

    __tablename__ = "faculty"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, unique=True)
    name = db.Column(db.String(120), nullable=False)
    faculty_id = db.Column(db.String(30), unique=True, nullable=False)
    department = db.Column(db.String(80), nullable=False)
    assigned_year = db.Column(db.Integer, nullable=True)
    assigned_semester = db.Column(db.Integer, nullable=True)
    assigned_section = db.Column(db.String(10), nullable=True)

    assigned_subjects = db.relationship(
        "Subject", secondary=faculty_subjects, backref="faculty_members"
    )

    def __repr__(self):
        return f"<Faculty {self.faculty_id}>"
