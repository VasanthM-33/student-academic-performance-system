from app import db


class SemesterResult(db.Model):
    """One subject's result for one student in one semester, from the official result PDF."""

    __tablename__ = "semester_results"
    __table_args__ = (
        db.UniqueConstraint(
            "student_id", "semester", "subject_code",
            name="uq_result_student_sem_subject",
        ),
    )

    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey("students.id"), nullable=False)
    register_number = db.Column(db.String(30), nullable=False)
    semester = db.Column(db.Integer, nullable=False)
    subject_code = db.Column(db.String(20), nullable=False)
    subject_name = db.Column(db.String(150), nullable=True)
    grade = db.Column(db.String(5), nullable=False)
    grade_point = db.Column(db.Integer, nullable=False)
    result_status = db.Column(db.String(10), nullable=False)  # PASS / ARREAR
    credits = db.Column(db.Integer, nullable=False)

    def __repr__(self):
        return f"<SemesterResult {self.register_number} {self.subject_code} {self.grade}>"
