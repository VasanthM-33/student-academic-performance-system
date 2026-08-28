from app import db


class MainAttendance(db.Model):
    """Overall class attendance for one student in one semester (not subject-specific)."""

    __tablename__ = "main_attendance"
    __table_args__ = (
        db.CheckConstraint("attended_days >= 0", name="chk_main_attendance_attended_nonneg"),
        db.CheckConstraint("total_working_days > 0", name="chk_main_attendance_total_positive"),
        db.CheckConstraint("attended_days <= total_working_days", name="chk_main_attendance_attended_le_total"),
        db.UniqueConstraint("student_id", "semester", name="uq_main_attendance_student_sem"),
    )

    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey("students.id"), nullable=False)
    attended_days = db.Column(db.Integer, nullable=False, default=0)
    total_working_days = db.Column(db.Integer, nullable=False, default=0)
    attendance_percentage = db.Column(db.Numeric(5, 2), nullable=False, default=0)
    semester = db.Column(db.Integer, nullable=False)
    updated_by = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)

    def recalculate_percentage(self):
        if self.total_working_days and self.total_working_days > 0:
            self.attendance_percentage = round(
                (self.attended_days / self.total_working_days) * 100, 2
            )
        else:
            self.attendance_percentage = 0

    def __repr__(self):
        return f"<MainAttendance student={self.student_id} sem={self.semester}>"
