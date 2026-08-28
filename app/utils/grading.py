"""
Central place for Anna University regulation rules.
If the regulation changes, update this file only - nothing else in the app
should hardcode grade points.
"""

REGULATION = "R2025"

GRADE_POINTS = {
    "O": 10,
    "A+": 9,
    "A": 8,
    "B+": 7,
    "B": 6,
    "C": 5,
    "U": 0,
    "RA": 0,
    "SA": 0,  # shortage of attendance, treated as arrear
    "W": 0,   # withheld
}

PASS_GRADES = {"O", "A+", "A", "B+", "B", "C"}
ARREAR_GRADES = {"U", "RA", "SA", "W"}


def grade_to_point(grade):
    """Return the grade point for a grade string, defaulting to 0 for unknown grades."""
    if not grade:
        return 0
    return GRADE_POINTS.get(grade.strip().upper(), 0)


def is_pass(grade):
    return grade and grade.strip().upper() in PASS_GRADES


def calculate_gpa(subject_results):
    """
    subject_results: list of dicts/objects each having .credits and .grade_point
    GPA = sum(credit * grade_point) / sum(credits)
    Returns 0 if there are no credits (avoids division by zero).
    """
    total_credits = sum(r.credits for r in subject_results)
    if total_credits == 0:
        return 0.0
    weighted_sum = sum(r.credits * r.grade_point for r in subject_results)
    return round(weighted_sum / total_credits, 2)


def calculate_cgpa(all_semester_results):
    """Return the overall CGPA as the mean of the completed semester GPAs.

    The application stores subject-level results, so each semester GPA is first
    calculated using credits and grade points. CGPA is then the arithmetic mean
    of those semester GPAs, as requested for this project.
    """
    if not all_semester_results:
        return 0.0
    by_semester = {}
    for result in all_semester_results:
        by_semester.setdefault(result.semester, []).append(result)
    semester_gpas = [calculate_gpa(rows) for rows in by_semester.values() if rows]
    return round(sum(semester_gpas) / len(semester_gpas), 2) if semester_gpas else 0.0


def count_arrears(subject_results):
    """Count subjects whose grade is not a passing grade."""
    return sum(1 for r in subject_results if not is_pass(r.grade))
