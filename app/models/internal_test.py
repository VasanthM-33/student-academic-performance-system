from app import db


class InternalTest(db.Model):
    """A coordinator-defined internal test for a subject."""
    __tablename__ = "internal_tests"
    __table_args__ = (
        db.UniqueConstraint("subject_id", "semester", "name", name="uq_internal_test_subject_sem_name"),
    )

    id = db.Column(db.Integer, primary_key=True)
    subject_id = db.Column(db.Integer, db.ForeignKey("subjects.id"), nullable=False)
    semester = db.Column(db.Integer, nullable=False)
    name = db.Column(db.String(80), nullable=False)
    max_marks = db.Column(db.Integer, nullable=False, default=50)
    created_by = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)

    subject = db.relationship("Subject", backref=db.backref("internal_tests", lazy=True, cascade="all, delete-orphan"))


class InternalTestMark(db.Model):
    """One student's mark for one coordinator-created internal test."""
    __tablename__ = "internal_test_marks"
    __table_args__ = (
        db.UniqueConstraint("test_id", "student_id", name="uq_internal_test_mark_test_student"),
    )

    id = db.Column(db.Integer, primary_key=True)
    test_id = db.Column(db.Integer, db.ForeignKey("internal_tests.id"), nullable=False)
    student_id = db.Column(db.Integer, db.ForeignKey("students.id"), nullable=False)
    mark = db.Column(db.Numeric(5, 2), nullable=True)

    test = db.relationship("InternalTest", backref=db.backref("marks", lazy=True, cascade="all, delete-orphan"))
    student = db.relationship("Student", backref=db.backref("internal_test_marks", lazy=True))
