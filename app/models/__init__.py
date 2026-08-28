from app.models.user import User
from app.models.student import Student
from app.models.faculty import Faculty, faculty_subjects
from app.models.subject import Subject
from app.models.attendance import Attendance
from app.models.main_attendance import MainAttendance
from app.models.internal_marks import InternalMarks
from app.models.internal_test import InternalTest, InternalTestMark
from app.models.semester_result import SemesterResult
from app.models.academic_summary import AcademicSummary

__all__ = [
    "User",
    "Student",
    "Faculty",
    "faculty_subjects",
    "Subject",
    "Attendance",
    "MainAttendance",
    "InternalMarks",
    "InternalTest",
    "InternalTestMark",
    "SemesterResult",
    "AcademicSummary",
]
