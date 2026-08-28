from app import db


class Attendance(db.Model):
    """Subject-wise attendance for one student, one subject, one semester."""

    __tablename__ = "attendance"
    __table_args__ = (
        db.CheckConstraint("attended_classes >= 0", name="chk_attendance_attended_nonneg"),
        db.CheckConstraint("total_classes > 0", name="chk_attendance_total_positive"),
        db.CheckConstraint("attended_classes <= total_classes", name="chk_attendance_attended_le_total"),
        db.UniqueConstraint("student_id", "subject_id", "semester", name="uq_attendance_student_subject_sem"),
    )

    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey("students.id"), nullable=False)
    subject_id = db.Column(db.Integer, db.ForeignKey("subjects.id"), nullable=False)
    attended_classes = db.Column(db.Integer, nullable=False, default=0)
    total_classes = db.Column(db.Integer, nullable=False, default=0)
    attendance_percentage = db.Column(db.Numeric(5, 2), nullable=False, default=0)
    updated_by = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    semester = db.Column(db.Integer, nullable=False)

    subject = db.relationship("Subject")

    def recalculate_percentage(self):
        """Keep attendance_percentage consistent with attended/total. Call before saving."""
        if self.total_classes and self.total_classes > 0:
            self.attendance_percentage = round(
                (self.attended_classes / self.total_classes) * 100, 2
            )
        else:
            self.attendance_percentage = 0

    def __repr__(self):
        return f"<Attendance student={self.student_id} subject={self.subject_id}>"
