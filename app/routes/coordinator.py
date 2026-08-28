import os
from werkzeug.utils import secure_filename
from flask import (
    Blueprint, render_template, request, redirect, url_for, flash, abort, send_file, current_app
)
from flask_login import login_required, current_user

from app import db
from app.utils.decorators import role_required
from app.utils.grading import grade_to_point, is_pass, calculate_gpa, calculate_cgpa, count_arrears
from app.models.student import Student
from app.models.subject import Subject
from app.models.attendance import Attendance
from app.models.main_attendance import MainAttendance
from app.models.internal_marks import InternalMarks
from app.models.internal_test import InternalTest
from app.models.semester_result import SemesterResult
from app.models.academic_summary import AcademicSummary
from app.models.faculty import Faculty
from app.config import Config
from app.services.pdf_parser import parse_result_pdf
from app.services.report_generator import build_excel_report, build_word_report

coordinator_bp = Blueprint("coordinator", __name__, url_prefix="/coordinator")

UPLOAD_FOLDER = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "uploads")
ALLOWED_EXTENSIONS = {"pdf"}


def _allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


@coordinator_bp.route("/dashboard")
@login_required
@role_required("coordinator")
def dashboard():
    students = Student.query.all()
    all_attendance = MainAttendance.query.all()
    low_attendance_count = sum(
        1 for a in all_attendance if float(a.attendance_percentage) < Config.LOW_ATTENDANCE_THRESHOLD
    )
    total_arrear_holding_students = sum(1 for s in AcademicSummary.query.filter_by(semester=Student.query.first().semester).all() if s.current_arrears > 0) if students else 0

    return render_template(
        "coordinator/dashboard.html",
        total_students=len(students),
        low_attendance_count=low_attendance_count,
        total_arrear_holding_students=total_arrear_holding_students,
    )


@coordinator_bp.route("/students")
@login_required
@role_required("coordinator")
def students():
    all_students = Student.query.order_by(Student.register_number).all()
    return render_template("coordinator/students.html", students=all_students)


@coordinator_bp.route("/main-attendance", methods=["GET", "POST"])
@login_required
@role_required("coordinator")
def main_attendance():
    all_students = Student.query.order_by(Student.register_number).all()
    semester = request.args.get("semester", type=int) or (all_students[0].semester if all_students else 1)

    if request.method == "POST":
        semester = request.form.get("semester", type=int)
        errors = []
        for student in all_students:
            attended_raw = request.form.get(f"attended_{student.id}", "").strip()
            total_raw = request.form.get(f"total_{student.id}", "").strip()

            if attended_raw == "" and total_raw == "":
                continue

            try:
                attended = int(attended_raw)
                total = int(total_raw)
            except ValueError:
                errors.append(f"{student.register_number}: values must be whole numbers.")
                continue

            if total <= 0:
                errors.append(f"{student.register_number}: total working days must be greater than zero.")
                continue
            if attended < 0 or attended > total:
                errors.append(f"{student.register_number}: attended days cannot be negative or exceed total.")
                continue

            record = MainAttendance.query.filter_by(student_id=student.id, semester=semester).first()
            if record is None:
                record = MainAttendance(student_id=student.id, semester=semester)
                db.session.add(record)

            record.attended_days = attended
            record.total_working_days = total
            record.updated_by = current_user.id
            record.recalculate_percentage()

        if errors:
            for e in errors:
                flash(e, "error")
        else:
            db.session.commit()
            flash("Main attendance saved successfully.", "success")
        return redirect(url_for("coordinator.main_attendance", semester=semester))

    existing = {
        r.student_id: r
        for r in MainAttendance.query.filter_by(semester=semester).all()
    }
    return render_template(
        "coordinator/main_attendance.html",
        students=all_students,
        existing=existing,
        semester=semester,
    )


@coordinator_bp.route("/class-attendance")
@login_required
@role_required("coordinator")
def class_attendance():
    subjects = Subject.query.order_by(Subject.subject_code).all()
    return render_template("coordinator/class_attendance.html", subjects=subjects)


@coordinator_bp.route("/class-attendance/<int:subject_id>")
@login_required
@role_required("coordinator")
def class_attendance_detail(subject_id):
    subject = Subject.query.get_or_404(subject_id)
    records = Attendance.query.filter_by(subject_id=subject.id).all()
    return render_template(
        "coordinator/class_attendance_detail.html",
        subject=subject, records=records, low_attendance_threshold=Config.LOW_ATTENDANCE_THRESHOLD,
    )


@coordinator_bp.route("/marks-overview")
@login_required
@role_required("coordinator")
def marks_overview():
    subjects = Subject.query.order_by(Subject.subject_code).all()
    return render_template("coordinator/marks_overview.html", subjects=subjects)


@coordinator_bp.route("/marks-overview/<int:subject_id>")
@login_required
@role_required("coordinator")
def marks_overview_detail(subject_id):
    subject = Subject.query.get_or_404(subject_id)
    from app.models.internal_test import InternalTest
    tests = InternalTest.query.filter_by(subject_id=subject.id, semester=subject.semester).order_by(InternalTest.id).all()
    return render_template("coordinator/marks_overview_detail.html", subject=subject, tests=tests)


@coordinator_bp.route("/tests/<int:subject_id>", methods=["GET", "POST"])
@login_required
@role_required("coordinator")
def manage_tests(subject_id):
    subject = Subject.query.get_or_404(subject_id)
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        max_marks = request.form.get("max_marks", type=int) or 50
        if not name:
            flash("Please enter a test name.", "error")
        elif max_marks <= 0:
            flash("Maximum marks must be greater than zero.", "error")
        elif InternalTest.query.filter_by(subject_id=subject.id, semester=subject.semester, name=name).first():
            flash("A test with that name already exists for this subject.", "error")
        else:
            db.session.add(InternalTest(subject_id=subject.id, semester=subject.semester, name=name, max_marks=max_marks, created_by=current_user.id))
            db.session.commit()
            flash(f"{name} created successfully. Faculty can now enter marks.", "success")
        return redirect(url_for("coordinator.manage_tests", subject_id=subject.id))
    tests = InternalTest.query.filter_by(subject_id=subject.id, semester=subject.semester).order_by(InternalTest.id).all()
    return render_template("coordinator/tests.html", subject=subject, tests=tests)


@coordinator_bp.route("/tests/<int:test_id>/delete", methods=["POST"])
@login_required
@role_required("coordinator")
def delete_test(test_id):
    test = InternalTest.query.get_or_404(test_id)
    subject_id = test.subject_id
    db.session.delete(test)
    db.session.commit()
    flash("Test deleted.", "success")
    return redirect(url_for("coordinator.manage_tests", subject_id=subject_id))


@coordinator_bp.route("/upload-result", methods=["GET", "POST"])
@login_required
@role_required("coordinator")
def upload_result():
    if request.method == "POST":
        if "result_pdf" not in request.files:
            flash("No file was uploaded.", "error")
            return redirect(url_for("coordinator.upload_result"))

        file = request.files["result_pdf"]
        semester = request.form.get("semester", type=int)

        if file.filename == "":
            flash("No file was selected.", "error")
            return redirect(url_for("coordinator.upload_result"))

        if not _allowed_file(file.filename):
            flash("Only PDF files are allowed.", "error")
            return redirect(url_for("coordinator.upload_result"))

        os.makedirs(UPLOAD_FOLDER, exist_ok=True)
        safe_name = secure_filename(file.filename)
        save_path = os.path.join(UPLOAD_FOLDER, safe_name)
        file.save(save_path)

        parsed = parse_result_pdf(save_path)

        if parsed.parse_errors:
            for e in parsed.parse_errors:
                flash(e, "error")

        saved_count = 0
        matched_student_ids = set()
        unmatched_students = []

        for row in parsed.valid_rows:
            student = Student.query.filter_by(register_number=row.register_number).first()
            if student is None:
                unmatched_students.append(row.register_number)
                continue
            matched_student_ids.add(student.id)

            # Try to find a matching subject for its name/credits; fall back to sensible defaults.
            subject = Subject.query.filter_by(subject_code=row.subject_code).first()
            credits = subject.credits if subject else 3
            subject_name = subject.subject_name if subject else row.subject_name

            grade_point = grade_to_point(row.grade)
            status = "PASS" if is_pass(row.grade) else "ARREAR"

            existing = SemesterResult.query.filter_by(
                student_id=student.id, semester=semester, subject_code=row.subject_code
            ).first()
            if existing is None:
                existing = SemesterResult(
                    student_id=student.id,
                    register_number=row.register_number,
                    semester=semester,
                    subject_code=row.subject_code,
                )
                db.session.add(existing)

            existing.subject_name = subject_name
            existing.grade = row.grade
            existing.grade_point = grade_point
            existing.result_status = status
            existing.credits = credits
            saved_count += 1

        db.session.commit()

        # Recalculate GPA/CGPA/arrears for every affected student
        affected_student_ids = {
            s.id for s in Student.query.filter(
                Student.register_number.in_([r.register_number for r in parsed.valid_rows])
            ).all()
        }
        for student_id in affected_student_ids:
            _recalculate_academic_summary(student_id, semester)
        db.session.commit()

        flash(f"Matched {len(matched_student_ids)} students and extracted {saved_count} result records for semester {semester}.", "success")
        if unmatched_students:
            flash(
                f"{len(unmatched_students)} register number(s) did not match any student: "
                + ", ".join(unmatched_students[:10]),
                "error",
            )
        if parsed.unmatched_rows:
            flash(f"{len(parsed.unmatched_rows)} row(s) in the PDF could not be parsed and were skipped.", "error")

        return redirect(url_for("coordinator.upload_result"))

    return render_template("coordinator/upload_result.html")


def _recalculate_academic_summary(student_id, semester):
    """Recompute GPA (this semester) and CGPA (all completed semesters) for one student."""
    semester_results = SemesterResult.query.filter_by(student_id=student_id, semester=semester).all()
    gpa = calculate_gpa(semester_results)

    all_results = SemesterResult.query.filter_by(student_id=student_id).all()
    cgpa = calculate_cgpa(all_results)
    current_arrears = count_arrears(all_results)

    summary = AcademicSummary.query.filter_by(student_id=student_id, semester=semester).first()
    if summary is None:
        summary = AcademicSummary(student_id=student_id, semester=semester)
        db.session.add(summary)

    summary.gpa = gpa
    summary.cgpa = cgpa
    summary.current_arrears = current_arrears
    summary.total_credits = sum(r.credits for r in semester_results)


@coordinator_bp.route("/results")
@login_required
@role_required("coordinator")
def results():
    semester = request.args.get("semester", type=int)
    query = SemesterResult.query
    if semester:
        query = query.filter_by(semester=semester)
    all_results = query.order_by(SemesterResult.register_number).all()
    return render_template("coordinator/results.html", results=all_results, semester=semester)


@coordinator_bp.route("/arrears")
@login_required
@role_required("coordinator")
def arrears():
    from app.utils.grading import is_pass as _is_pass
    grouped = {}
    for r in SemesterResult.query.order_by(SemesterResult.register_number, SemesterResult.semester).all():
        if not _is_pass(r.grade):
            grouped.setdefault(r.student_id, []).append(f"Sem {r.semester}: {r.subject_code}")
    grouped_arrears = []
    for student_id, subjects_list in grouped.items():
        student = Student.query.get(student_id)
        grouped_arrears.append({"student": student, "count": len(subjects_list), "subjects": subjects_list})
    return render_template("coordinator/arrears.html", grouped_arrears=grouped_arrears)


@coordinator_bp.route("/reports")
@login_required
@role_required("coordinator")
def reports():
    return render_template("coordinator/reports.html")


@coordinator_bp.route("/reports/export")
@login_required
@role_required("coordinator")
def export_report():
    report_type = request.args.get("report_type", "attendance")
    file_format = request.args.get("format", "excel")

    if report_type == "attendance":
        title = "Complete Class Attendance Report"
        headers = ["Register Number", "Name", "Semester", "Attended Days", "Total Days", "Percentage"]
        rows = [
            [r.student.register_number, r.student.name, r.semester, r.attended_days, r.total_working_days, float(r.attendance_percentage)]
            for r in MainAttendance.query.all()
        ]
    elif report_type == "subject_attendance":
        title = "Subject-wise Attendance Report"
        headers = ["Register Number", "Name", "Subject", "Attended", "Total", "Percentage"]
        rows = [
            [r.student.register_number, r.student.name, r.subject.subject_code, r.attended_classes, r.total_classes, float(r.attendance_percentage)]
            for r in Attendance.query.all()
        ]
    elif report_type == "low_attendance":
        title = "Low Attendance - Class Students"
        headers = ["Register Number", "Name", "Semester", "Attended Days", "Total Days", "Percentage"]
        rows = []
        for r in MainAttendance.query.all():
            if float(r.attendance_percentage) < Config.LOW_ATTENDANCE_THRESHOLD:
                rows.append([r.student.register_number, r.student.name, r.semester, r.attended_days, r.total_working_days, float(r.attendance_percentage)])
    elif report_type == "marks":
        title = "Internal Test Marks Report"
        headers = ["Register Number", "Name", "Subject", "Test", "Mark", "Max Mark"]
        rows = []
        for test in InternalTest.query.order_by(InternalTest.subject_id, InternalTest.id).all():
            for mark in test.marks:
                rows.append([mark.student.register_number, mark.student.name, test.subject.subject_code, test.name, float(mark.mark) if mark.mark is not None else "", test.max_marks])
    elif report_type == "semester_result":
        title = "Semester Result Report"
        headers = ["Register Number", "Semester", "Subject Code", "Subject Name", "Grade", "Status"]
        rows = [
            [r.register_number, r.semester, r.subject_code, r.subject_name, r.grade, r.result_status]
            for r in SemesterResult.query.all()
        ]
    elif report_type == "arrear":
        title = "Arrear Student Report"
        headers = ["Register Number", "Name", "Number of Arrears", "Arrear Subjects"]
        from app.utils.grading import is_pass as _is_pass
        grouped = {}
        for r in SemesterResult.query.order_by(SemesterResult.register_number, SemesterResult.semester).all():
            if not _is_pass(r.grade):
                grouped.setdefault(r.student_id, []).append(f"Sem {r.semester}: {r.subject_code}")
        rows = []
        for student_id, subjects_list in grouped.items():
            student = Student.query.get(student_id)
            rows.append([student.register_number, student.name, len(subjects_list), ", ".join(subjects_list)])
    elif report_type == "academic_performance":
        title = "Academic Performance Report"
        headers = ["Register Number", "Name", "Semester", "GPA", "CGPA", "Current Arrears"]
        rows = []
        for s in AcademicSummary.query.all():
            student = Student.query.get(s.student_id)
            rows.append([student.register_number, student.name, s.semester, float(s.gpa or 0), float(s.cgpa or 0), s.current_arrears])
    else:
        abort(400, description="Unknown report type.")

    if file_format == "word":
        buffer = build_word_report(title, headers, rows)
        return send_file(buffer, as_attachment=True, download_name=f"{report_type}.docx")
    else:
        buffer = build_excel_report(title, headers, rows)
        return send_file(buffer, as_attachment=True, download_name=f"{report_type}.xlsx")
