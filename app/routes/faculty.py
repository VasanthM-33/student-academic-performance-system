from flask import (
    Blueprint, render_template, request, redirect, url_for, flash, abort, send_file
)
from flask_login import login_required, current_user

from app import db
from app.utils.decorators import role_required
from app.utils.grading import is_pass
from app.models.student import Student
from app.models.subject import Subject
from app.models.attendance import Attendance
from app.models.internal_marks import InternalMarks
from app.models.internal_test import InternalTest, InternalTestMark
from app.models.semester_result import SemesterResult
from app.config import Config
from app.services.report_generator import build_excel_report, build_word_report

faculty_bp = Blueprint("faculty", __name__, url_prefix="/faculty")


def _get_current_faculty():
    faculty = current_user.faculty_profile
    if faculty is None:
        abort(404, description="Faculty profile not found for this account.")
    return faculty


def _get_assigned_subject_or_404(faculty, subject_id):
    subject = Subject.query.get_or_404(subject_id)
    if subject not in faculty.assigned_subjects:
        abort(403, description="You are not assigned to this subject.")
    return subject


def _students_for_faculty(faculty):
    """Students that fall under this faculty's assigned year/semester/section/department."""
    query = Student.query.filter_by(department=faculty.department)
    if faculty.assigned_year:
        query = query.filter_by(year=faculty.assigned_year)
    if faculty.assigned_semester:
        query = query.filter_by(semester=faculty.assigned_semester)
    if faculty.assigned_section:
        query = query.filter_by(section=faculty.assigned_section)
    return query.order_by(Student.register_number).all()


@faculty_bp.route("/dashboard")
@login_required
@role_required("faculty", "coordinator")
def dashboard():
    faculty = _get_current_faculty()
    students = _students_for_faculty(faculty)
    semesters = sorted({s.semester for s in faculty.assigned_subjects})
    selected_semester = request.args.get("semester", type=int)
    if selected_semester not in semesters and semesters:
        selected_semester = semesters[-1]
    assigned_codes = [s.subject_code for s in faculty.assigned_subjects
                      if selected_semester is None or s.semester == selected_semester]
    records = (SemesterResult.query
               .filter(SemesterResult.subject_code.in_(assigned_codes),
                       SemesterResult.semester == selected_semester).all()) if assigned_codes and selected_semester else []
    pass_count = sum(1 for r in records if is_pass(r.grade))
    pass_percentage = round(pass_count / len(records) * 100, 2) if records else 0

    # Internal-test pass percentage: only tests belonging to this faculty's
    # assigned subjects, with the selected test's own maximum mark.
    faculty_subject_ids = [s.id for s in faculty.assigned_subjects]
    tests = (InternalTest.query
             .filter(InternalTest.subject_id.in_(faculty_subject_ids))
             .order_by(InternalTest.semester, InternalTest.id).all()) if faculty_subject_ids else []
    selected_test_id = request.args.get("test_id", type=int)
    selected_test = next((t for t in tests if t.id == selected_test_id), None)
    test_pass_percentage = 0
    test_mark_count = 0
    if selected_test:
        marks = [m for m in selected_test.marks if m.mark is not None]
        test_mark_count = len(marks)
        # A test pass is 50% or above of that test's configured maximum mark.
        passed = sum(1 for m in marks if float(m.mark) >= (selected_test.max_marks * 0.50))
        test_pass_percentage = round(passed / test_mark_count * 100, 2) if test_mark_count else 0

    return render_template(
        "faculty/dashboard.html", faculty=faculty, total_students=len(students),
        semesters=semesters, selected_semester=selected_semester,
        pass_percentage=pass_percentage, pass_result_count=len(records),
        tests=tests, selected_test=selected_test, test_pass_percentage=test_pass_percentage,
        test_mark_count=test_mark_count,
    )


@faculty_bp.route("/subjects")
@login_required
@role_required("faculty", "coordinator")
def subjects():
    faculty = _get_current_faculty()
    return render_template("faculty/subjects.html", faculty=faculty)


@faculty_bp.route("/subjects/<int:subject_id>/students")
@login_required
@role_required("faculty", "coordinator")
def students(subject_id):
    faculty = _get_current_faculty()
    subject = _get_assigned_subject_or_404(faculty, subject_id)
    student_list = _students_for_faculty(faculty)
    return render_template("faculty/students.html", faculty=faculty, subject=subject, students=student_list)


@faculty_bp.route("/attendance/<int:subject_id>", methods=["GET", "POST"])
@login_required
@role_required("faculty", "coordinator")
def attendance(subject_id):
    faculty = _get_current_faculty()
    subject = _get_assigned_subject_or_404(faculty, subject_id)
    student_list = _students_for_faculty(faculty)
    semester = subject.semester

    if request.method == "POST":
        errors = []
        for student in student_list:
            attended_raw = request.form.get(f"attended_{student.id}", "").strip()
            total_raw = request.form.get(f"total_{student.id}", "").strip()

            if attended_raw == "" and total_raw == "":
                continue  # skip students not filled in this submission

            try:
                attended = int(attended_raw)
                total = int(total_raw)
            except ValueError:
                errors.append(f"{student.register_number}: attendance values must be whole numbers.")
                continue

            if total <= 0:
                errors.append(f"{student.register_number}: total classes must be greater than zero.")
                continue
            if attended < 0 or attended > total:
                errors.append(f"{student.register_number}: attended classes cannot be negative or exceed total.")
                continue

            record = Attendance.query.filter_by(
                student_id=student.id, subject_id=subject.id, semester=semester
            ).first()
            if record is None:
                record = Attendance(student_id=student.id, subject_id=subject.id, semester=semester)
                db.session.add(record)

            record.attended_classes = attended
            record.total_classes = total
            record.updated_by = current_user.id
            record.recalculate_percentage()

        if errors:
            for e in errors:
                flash(e, "error")
        else:
            db.session.commit()
            flash("Attendance saved successfully.", "success")
        return redirect(url_for("faculty.attendance", subject_id=subject.id))

    existing = {
        r.student_id: r
        for r in Attendance.query.filter_by(subject_id=subject.id, semester=semester).all()
    }
    return render_template(
        "faculty/attendance.html",
        faculty=faculty,
        subject=subject,
        students=student_list,
        existing=existing,
    )


@faculty_bp.route("/marks/<int:subject_id>", methods=["GET", "POST"])
@login_required
@role_required("faculty", "coordinator")
def marks(subject_id):
    faculty = _get_current_faculty()
    subject = _get_assigned_subject_or_404(faculty, subject_id)
    student_list = _students_for_faculty(faculty)
    semester = subject.semester
    tests = InternalTest.query.filter_by(subject_id=subject.id, semester=semester).order_by(InternalTest.id).all()

    if request.method == "POST":
        errors = []
        for test in tests:
            for student in student_list:
                raw = request.form.get(f"mark_{test.id}_{student.id}", "").strip()
                if raw == "":
                    continue
                try:
                    mark = float(raw)
                except ValueError:
                    errors.append(f"{student.register_number}: {test.name} must be a number.")
                    continue
                if not 0 <= mark <= test.max_marks:
                    errors.append(f"{student.register_number}: {test.name} must be between 0 and {test.max_marks}.")
                    continue
                record = InternalTestMark.query.filter_by(test_id=test.id, student_id=student.id).first()
                if record is None:
                    record = InternalTestMark(test_id=test.id, student_id=student.id)
                    db.session.add(record)
                record.mark = mark

        if errors:
            for error in errors:
                flash(error, "error")
            db.session.rollback()
        else:
            db.session.commit()
            flash("Test marks saved successfully.", "success")
        return redirect(url_for("faculty.marks", subject_id=subject.id))

    existing = {(m.test_id, m.student_id): m for test in tests for m in test.marks}
    return render_template(
        "faculty/marks.html", faculty=faculty, subject=subject, students=student_list,
        tests=tests, existing=existing
    )


@faculty_bp.route("/results")
@login_required
@role_required("faculty", "coordinator")
def results():
    faculty = _get_current_faculty()
    assigned_subjects = sorted(faculty.assigned_subjects, key=lambda x: x.subject_code)
    subject_id = request.args.get("subject_id", type=int)
    results = []
    selected_subject = None
    if subject_id:
        selected_subject = _get_assigned_subject_or_404(faculty, subject_id)
        results = (SemesterResult.query
                   .filter_by(subject_code=selected_subject.subject_code)
                   .order_by(SemesterResult.register_number, SemesterResult.semester).all())
    return render_template("faculty/results.html", faculty=faculty, results=results,
                           assigned_subjects=assigned_subjects, selected_subject=selected_subject)


@faculty_bp.route("/performance/<int:subject_id>")
@login_required
@role_required("faculty", "coordinator")
def performance(subject_id):
    faculty = _get_current_faculty()
    subject = _get_assigned_subject_or_404(faculty, subject_id)
    semester = request.args.get("semester", type=int) or subject.semester
    semesters = sorted({r.semester for r in SemesterResult.query
                        .filter(SemesterResult.subject_code == subject.subject_code).all()})
    if semester not in semesters and semesters:
        semester = semesters[-1]
    records = SemesterResult.query.filter_by(subject_code=subject.subject_code, semester=semester).all()
    pass_count = sum(1 for r in records if is_pass(r.grade))
    pass_percentage = round((pass_count / len(records)) * 100, 2) if records else 0
    return render_template(
        "faculty/performance.html", faculty=faculty, subject=subject,
        semesters=semesters, selected_semester=semester,
        pass_percentage=pass_percentage, total_results=len(records),
    )


@faculty_bp.route("/reports")
@login_required
@role_required("faculty", "coordinator")
def reports():
    faculty = _get_current_faculty()
    return render_template("faculty/reports.html", faculty=faculty)


@faculty_bp.route("/reports/export")
@login_required
@role_required("faculty", "coordinator")
def export_report():
    faculty = _get_current_faculty()
    subject_id = request.args.get("subject_id", type=int)
    report_type = request.args.get("report_type", "attendance")
    file_format = request.args.get("format", "excel")

    subject = _get_assigned_subject_or_404(faculty, subject_id)

    if report_type == "attendance":
        title = f"Subject Attendance Report - {subject.subject_code}"
        headers = ["Register Number", "Name", "Attended", "Total", "Percentage"]
        rows = []
        for r in Attendance.query.filter_by(subject_id=subject.id).all():
            rows.append([
                r.student.register_number, r.student.name,
                r.attended_classes, r.total_classes, float(r.attendance_percentage),
            ])
    elif report_type == "marks":
        title = f"Internal Test Marks Report - {subject.subject_code}"
        headers = ["Register Number", "Name", "Test", "Mark", "Max Mark"]
        rows = []
        tests = InternalTest.query.filter_by(subject_id=subject.id, semester=subject.semester).order_by(InternalTest.id).all()
        for test in tests:
            for mark in test.marks:
                rows.append([
                    mark.student.register_number, mark.student.name, test.name,
                    float(mark.mark) if mark.mark is not None else "", test.max_marks,
                ])
    elif report_type == "semester_result":
        title = f"Semester Results - {subject.subject_code}"
        headers = ["Register Number", "Name", "Semester", "Subject Code", "Grade", "Status"]
        rows = []
        for r in SemesterResult.query.filter_by(subject_code=subject.subject_code).order_by(
            SemesterResult.register_number, SemesterResult.semester
        ).all():
            rows.append([r.register_number, r.student.name, r.semester, r.subject_code, r.grade, r.result_status])
    elif report_type == "low_attendance":
        abort(404, description="Low attendance reports are not available for faculty.")
    else:
        abort(400, description="Unknown report type.")

    if file_format == "word":
        buffer = build_word_report(title, headers, rows)
        return send_file(buffer, as_attachment=True, download_name=f"{report_type}_{subject.subject_code}.docx")
    else:
        buffer = build_excel_report(title, headers, rows)
        return send_file(buffer, as_attachment=True, download_name=f"{report_type}_{subject.subject_code}.xlsx")
