from app import db


class AcademicSummary(db.Model):
    """Rolled-up GPA/CGPA/arrears snapshot for one student, one semester."""

    __tablename__ = "academic_summary"
    __table_args__ = (
        db.UniqueConstraint("student_id", "semester", name="uq_summary_student_sem"),
    )

    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey("students.id"), nullable=False)
    semester = db.Column(db.Integer, nullable=False)
    gpa = db.Column(db.Numeric(4, 2), nullable=True)
    cgpa = db.Column(db.Numeric(4, 2), nullable=True)
    current_arrears = db.Column(db.Integer, nullable=False, default=0)
    cleared_arrears = db.Column(db.Integer, nullable=False, default=0)
    total_credits = db.Column(db.Integer, nullable=False, default=0)

    def __repr__(self):
        return f"<AcademicSummary student={self.student_id} sem={self.semester}>"
