from app import db


class Student(db.Model):
    """Extra academic details for a user whose role is 'student'."""

    __tablename__ = "students"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, unique=True)
    name = db.Column(db.String(120), nullable=False)
    register_number = db.Column(db.String(30), unique=True, nullable=False, index=True)
    department = db.Column(db.String(80), nullable=False)
    year = db.Column(db.Integer, nullable=False)         # 1-4
    semester = db.Column(db.Integer, nullable=False)      # 1-8
    section = db.Column(db.String(10), nullable=False)
    email = db.Column(db.String(120), nullable=False)

    # Relationships
    attendance_records = db.relationship("Attendance", backref="student", cascade="all, delete-orphan")
    main_attendance_records = db.relationship("MainAttendance", backref="student", cascade="all, delete-orphan")
    internal_marks_records = db.relationship("InternalMarks", backref="student", cascade="all, delete-orphan")
    semester_results = db.relationship("SemesterResult", backref="student", cascade="all, delete-orphan")
    academic_summaries = db.relationship("AcademicSummary", backref="student", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<Student {self.register_number}>"
