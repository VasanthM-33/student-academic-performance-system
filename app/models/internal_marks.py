from app import db


class InternalMarks(db.Model):
    """Internal Test 1 / Test 2 / other marks for one student, one subject, one semester."""

    __tablename__ = "internal_marks"
    __table_args__ = (
        db.UniqueConstraint("student_id", "subject_id", "semester", name="uq_marks_student_subject_sem"),
    )

    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey("students.id"), nullable=False)
    subject_id = db.Column(db.Integer, db.ForeignKey("subjects.id"), nullable=False)
    internal_test_1 = db.Column(db.Numeric(5, 2), nullable=True)
    internal_test_2 = db.Column(db.Numeric(5, 2), nullable=True)
    other_internal_marks = db.Column(db.Numeric(5, 2), nullable=True)
    total_internal_marks = db.Column(db.Numeric(5, 2), nullable=True)
    semester = db.Column(db.Integer, nullable=False)

    subject = db.relationship("Subject")

    def __repr__(self):
        return f"<InternalMarks student={self.student_id} subject={self.subject_id}>"
