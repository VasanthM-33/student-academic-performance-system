"""
Creates sample data so you can log in and test every role immediately.
Safe to re-run - it skips creating records that already exist (matched by
email / register number / subject code).

Usage:
    python seed.py
"""

from app import create_app, db
from app.models.user import User
from app.models.student import Student
from app.models.faculty import Faculty
from app.models.subject import Subject
from app.models.attendance import Attendance
from app.models.main_attendance import MainAttendance
from app.models.internal_marks import InternalMarks
from app.models.internal_test import InternalTest, InternalTestMark
from app.models.semester_result import SemesterResult
from app.models.academic_summary import AcademicSummary
from app.utils.grading import grade_to_point, is_pass, calculate_gpa, calculate_cgpa, count_arrears

app = create_app()

DEPARTMENT = "Computer Science and Engineering"
YEAR = 2
SEMESTER = 3
SECTION = "A"


def get_or_create_user(name, email, password, role, register_number=None):
    # First find by the new email. For an older demo database, also find the
    # matching account by role/name/register number and migrate it to the
    # current demo email so old credentials do not remain confusing.
    user = User.query.filter_by(email=email).first()
    if user is None and register_number:
        user = User.query.filter_by(register_number=register_number).first()
    if user is None:
        user = User.query.filter_by(name=name, role=role).first()

    if user:
        user.name = name
        user.email = email
        user.role = role
        if register_number is not None:
            user.register_number = register_number
        user.set_password(password)
        db.session.flush()
        return user, False

    user = User(name=name, email=email, role=role, register_number=register_number)
    user.set_password(password)
    db.session.add(user)
    db.session.flush()
    return user, True


def seed():
    with app.app_context():
        db.create_all()

        print("Seeding subjects...")
        subject_data = [
            ("CS3491", "Artificial Intelligence and Machine Learning", 4),
            ("CS3492", "Database Management Systems", 4),
            ("CS3401", "Algorithms", 3),
            ("CS3451", "Introduction to Operating Systems", 3),
            ("GE3451", "Environmental Sciences and Sustainability", 2),
        ]
        subjects = {}
        for code, name, credits in subject_data:
            subject = Subject.query.filter_by(subject_code=code).first()
            if not subject:
                subject = Subject(
                    subject_code=code, subject_name=name,
                    department=DEPARTMENT, semester=SEMESTER, credits=credits,
                )
                db.session.add(subject)
                db.session.flush()
            subjects[code] = subject
        db.session.commit()

        print("Seeding coordinator...")
        coordinator_user, created = get_or_create_user(
            "Dr. Elakiya", "meena.ramesh@college.edu", "coordinator123", "coordinator"
        )
        db.session.commit()

        print("Seeding faculty...")
        faculty_user_1, _ = get_or_create_user(
            "Prof. Arun Kumar", "arun.kumar@college.edu", "faculty123", "faculty"
        )
        faculty_user_2, _ = get_or_create_user(
            "Prof. Veera Laksmi", "divya.shree@college.edu", "faculty123", "faculty"
        )
        db.session.commit()

        faculty_1 = Faculty.query.filter_by(user_id=faculty_user_1.id).first()
        if not faculty_1:
            faculty_1 = Faculty(
                user_id=faculty_user_1.id, name=faculty_user_1.name, faculty_id="FAC001",
                department=DEPARTMENT, assigned_year=YEAR, assigned_semester=SEMESTER, assigned_section=SECTION,
            )
            faculty_1.assigned_subjects = [subjects["CS3491"], subjects["CS3492"]]
            db.session.add(faculty_1)

        faculty_2 = Faculty.query.filter_by(user_id=faculty_user_2.id).first()
        if not faculty_2:
            faculty_2 = Faculty(
                user_id=faculty_user_2.id, name=faculty_user_2.name, faculty_id="FAC002",
                department=DEPARTMENT, assigned_year=YEAR, assigned_semester=SEMESTER, assigned_section=SECTION,
            )
            faculty_2.assigned_subjects = [subjects["CS3401"], subjects["CS3451"], subjects["GE3451"]]
            db.session.add(faculty_2)
        db.session.commit()

        # The CC is also a faculty member. This lets the same login manage the class
        # and use the faculty portal for the subject(s) they teach.
        coordinator_faculty = Faculty.query.filter_by(user_id=coordinator_user.id).first()
        if not coordinator_faculty:
            coordinator_faculty = Faculty(
                user_id=coordinator_user.id, name=coordinator_user.name, faculty_id="FAC000",
                department=DEPARTMENT, assigned_year=YEAR, assigned_semester=SEMESTER, assigned_section=SECTION,
            )
            coordinator_faculty.assigned_subjects = [subjects["CS3491"]]
            db.session.add(coordinator_faculty)
            db.session.commit()

        print("Seeding students...")
        student_seed = [
            ("Manickam M", "927721CS101", "manickam.m@college.edu"),
            ("Vasanth M", "927721CS102", "vasanth.m@college.edu"),
            ("Yuvanjiline S", "927721CS103", "yuvanjiline.s@college.edu"),
            ("Nagajothi V", "927721CS104", "nagajothi.v@college.edu"),
            ("Karthi K", "927721CS105", "karthi.k@college.edu"),
        ]
        students = []
        for name, reg_no, email in student_seed:
            user = User.query.filter_by(email=email).first()
            if not user:
                user, _ = get_or_create_user(name, email, "student123", "student", register_number=reg_no)
                db.session.commit()

            student = Student.query.filter_by(register_number=reg_no).first()
            if not student:
                student = Student(
                    user_id=user.id, name=name, register_number=reg_no,
                    department=DEPARTMENT, year=YEAR, semester=SEMESTER, section=SECTION, email=email,
                )
                db.session.add(student)
                db.session.flush()
            students.append(student)
        db.session.commit()

        print("Seeding subject-wise attendance...")
        sample_attendance = [42, 38, 45, 30, 40]  # attended, out of 48 total classes, per student index
        for idx, student in enumerate(students):
            for code, subject in subjects.items():
                existing = Attendance.query.filter_by(
                    student_id=student.id, subject_id=subject.id, semester=SEMESTER
                ).first()
                if existing:
                    continue
                attended = sample_attendance[idx] + (idx % 3)  # small variation per subject
                total = 48
                record = Attendance(
                    student_id=student.id, subject_id=subject.id, semester=SEMESTER,
                    attended_classes=min(attended, total), total_classes=total,
                )
                record.recalculate_percentage()
                db.session.add(record)
        db.session.commit()

        print("Seeding main attendance...")
        for idx, student in enumerate(students):
            existing = MainAttendance.query.filter_by(student_id=student.id, semester=SEMESTER).first()
            if existing:
                continue
            attended = 80 + idx * 2
            total = 100
            record = MainAttendance(
                student_id=student.id, semester=SEMESTER,
                attended_days=min(attended, total), total_working_days=total,
            )
            record.recalculate_percentage()
            db.session.add(record)
        db.session.commit()

        print("Seeding internal marks...")
        for idx, student in enumerate(students):
            for code, subject in subjects.items():
                existing = InternalMarks.query.filter_by(
                    student_id=student.id, subject_id=subject.id, semester=SEMESTER
                ).first()
                if existing:
                    continue
                t1 = 38 + (idx % 5)
                t2 = 40 + (idx % 4)
                other = 15 + (idx % 3)
                record = InternalMarks(
                    student_id=student.id, subject_id=subject.id, semester=SEMESTER,
                    internal_test_1=t1, internal_test_2=t2, other_internal_marks=other,
                    total_internal_marks=round(t1 + t2 + other, 2),
                )
                db.session.add(record)
        db.session.commit()

        print("Seeding coordinator-created internal tests...")
        default_tests = ["CIA 1", "CIA 2"]
        for subject in subjects.values():
            for test_name in default_tests:
                test = InternalTest.query.filter_by(subject_id=subject.id, semester=SEMESTER, name=test_name).first()
                if test is None:
                    test = InternalTest(subject_id=subject.id, semester=SEMESTER, name=test_name, max_marks=50, created_by=coordinator_user.id)
                    db.session.add(test)
                    db.session.flush()
                for idx, student in enumerate(students):
                    mark = InternalTestMark.query.filter_by(test_id=test.id, student_id=student.id).first()
                    if mark is None:
                        mark = InternalTestMark(test_id=test.id, student_id=student.id, mark=40 + ((idx + subject.id) % 9))
                        db.session.add(mark)
        db.session.commit()

        print("Seeding a completed previous semester's results (Semester 2)...")
        previous_semester = SEMESTER - 1
        sample_grades = ["O", "A+", "A", "B+", "B"]
        for idx, student in enumerate(students):
            for j, (code, subject) in enumerate(subjects.items()):
                grade = sample_grades[(idx + j) % len(sample_grades)]
                existing = SemesterResult.query.filter_by(
                    student_id=student.id, semester=previous_semester, subject_code=code
                ).first()
                if existing:
                    continue
                result = SemesterResult(
                    student_id=student.id, register_number=student.register_number,
                    semester=previous_semester, subject_code=code, subject_name=subject.subject_name,
                    grade=grade, grade_point=grade_to_point(grade),
                    result_status="PASS" if is_pass(grade) else "ARREAR",
                    credits=subject.credits,
                )
                db.session.add(result)
        db.session.commit()

        print("Calculating GPA/CGPA/arrears for the seeded previous semester...")
        for student in students:
            sem_results = SemesterResult.query.filter_by(student_id=student.id, semester=previous_semester).all()
            all_results = SemesterResult.query.filter_by(student_id=student.id).all()
            summary = AcademicSummary.query.filter_by(student_id=student.id, semester=previous_semester).first()
            if not summary:
                summary = AcademicSummary(student_id=student.id, semester=previous_semester)
                db.session.add(summary)
            summary.gpa = calculate_gpa(sem_results)
            summary.cgpa = calculate_cgpa(all_results)
            summary.current_arrears = count_arrears(all_results)
            summary.total_credits = sum(r.credits for r in sem_results)
        db.session.commit()

        print("\nSeeding complete!\n")
        print("=" * 60)
        print("DEMO LOGIN ACCOUNTS")
        print("=" * 60)
        print("CLASS COORDINATOR (CC)")
        print("Email    : meena.ramesh@college.edu")
        print("Password : coordinator123")
        print()
        print("FACULTY 1")
        print("Email    : arun.kumar@college.edu")
        print("Password : faculty123")
        print()
        print("FACULTY 2")
        print("Email    : divya.shree@college.edu")
        print("Password : faculty123")
        print()
        print("STUDENTS")
        print("1. Manickam M      : manickam.m@college.edu / student123")
        print("2. Vasanth M       : vasanth.m@college.edu / student123")
        print("3. Yuvanjiline S   : yuvanjiline.s@college.edu / student123")
        print("4. Nagajothi V     : nagajothi.v@college.edu / student123")
        print("5. Karthi K        : karthi.k@college.edu / student123")
        print("=" * 60)


if __name__ == "__main__":
    seed()
