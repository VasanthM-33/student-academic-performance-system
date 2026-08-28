from flask import Blueprint, render_template, abort
from flask_login import login_required, current_user

from app import db
from app.utils.decorators import role_required
from app.models.attendance import Attendance
from app.models.main_attendance import MainAttendance
from app.models.internal_marks import InternalMarks
from app.models.internal_test import InternalTest, InternalTestMark
from app.models.semester_result import SemesterResult
from app.models.academic_summary import AcademicSummary
from app.config import Config

student_bp = Blueprint("student", __name__, url_prefix="/student")


def _get_current_student():
    """Every student route needs the Student profile row for the logged-in user."""
    student = current_user.student_profile
    if student is None:
        abort(404, description="Student profile not found for this account.")
    return student


@student_bp.route("/dashboard")
@login_required
@role_required("student")
def dashboard():
    student = _get_current_student()

    main_attendance = (
        MainAttendance.query.filter_by(student_id=student.id, semester=student.semester).first()
    )
    subject_attendance = Attendance.query.filter_by(
        student_id=student.id, semester=student.semester
    ).all()
    current_tests = InternalTest.query.filter_by(semester=student.semester).order_by(InternalTest.subject_id, InternalTest.id).all()
    recent_test_marks = InternalTestMark.query.filter_by(student_id=student.id).all()
    recent_mark_map = {m.test_id: m for m in recent_test_marks}
    summaries = (AcademicSummary.query.filter_by(student_id=student.id)
                 .order_by(AcademicSummary.semester).all())
    # Last completed semester = highest semester for which semester results exist.
    completed_semesters = sorted({r.semester for r in SemesterResult.query.filter_by(student_id=student.id).all()})
    last_completed_semester = completed_semesters[-1] if completed_semesters else None
    last_summary = next((s for s in summaries if s.semester == last_completed_semester), None)
    overall_cgpa = summaries[-1].cgpa if summaries else None

    return render_template(
        "student/dashboard.html",
        student=student,
        main_attendance=main_attendance,
        subject_attendance=subject_attendance,
        current_tests=current_tests,
        recent_mark_map=recent_mark_map,
        summary=last_summary,
        overall_cgpa=overall_cgpa,
        last_completed_semester=last_completed_semester,
        low_attendance_threshold=Config.LOW_ATTENDANCE_THRESHOLD,
    )


@student_bp.route("/profile")
@login_required
@role_required("student")
def profile():
    student = _get_current_student()
    return render_template("student/profile.html", student=student)


@student_bp.route("/attendance")
@login_required
@role_required("student")
def attendance():
    student = _get_current_student()
    main_attendance_records = (
        MainAttendance.query.filter_by(student_id=student.id).order_by(MainAttendance.semester).all()
    )
    subject_attendance_records = (
        Attendance.query.filter_by(student_id=student.id).order_by(Attendance.semester).all()
    )
    return render_template(
        "student/attendance.html",
        student=student,
        main_attendance_records=main_attendance_records,
        subject_attendance_records=subject_attendance_records,
        low_attendance_threshold=Config.LOW_ATTENDANCE_THRESHOLD,
    )


@student_bp.route("/marks")
@login_required
@role_required("student")
def marks():
    student = _get_current_student()
    subjects = {}
    tests = InternalTest.query.filter_by(semester=student.semester).order_by(InternalTest.subject_id, InternalTest.id).all()
    for test in tests:
        if test.subject not in subjects:
            subjects[test.subject] = []
        subjects[test.subject].append(test)
    mark_map = {m.test_id: m for m in InternalTestMark.query.filter_by(student_id=student.id).all()}
    return render_template("student/marks.html", student=student, tests_by_subject=list(subjects.items()), mark_map=mark_map)


@student_bp.route("/results")
@login_required
@role_required("student")
def results():
    student = _get_current_student()
    results_by_semester = {}
    all_results = (
        SemesterResult.query.filter_by(student_id=student.id).order_by(SemesterResult.semester).all()
    )
    for r in all_results:
        results_by_semester.setdefault(r.semester, []).append(r)
    return render_template("student/results.html", student=student, results_by_semester=results_by_semester)


@student_bp.route("/gpa")
@login_required
@role_required("student")
def gpa():
    student = _get_current_student()
    summaries = (
        AcademicSummary.query.filter_by(student_id=student.id).order_by(AcademicSummary.semester).all()
    )
    return render_template("student/gpa.html", student=student, summaries=summaries)


@student_bp.route("/arrears")
@login_required
@role_required("student")
def arrears():
    student = _get_current_student()
    all_results = SemesterResult.query.filter_by(student_id=student.id).all()
    from app.utils.grading import is_pass
    current_arrears = [r for r in all_results if not is_pass(r.grade)]
    cleared_arrears_count = sum(s.cleared_arrears for s in student.academic_summaries)
    return render_template(
        "student/arrears.html",
        student=student,
        current_arrears=current_arrears,
        cleared_arrears_count=cleared_arrears_count,
    )


@student_bp.route("/progress")
@login_required
@role_required("student")
def progress():
    student = _get_current_student()
    summaries = (
        AcademicSummary.query.filter_by(student_id=student.id).order_by(AcademicSummary.semester).all()
    )
    return render_template("student/progress.html", student=student, summaries=summaries)
