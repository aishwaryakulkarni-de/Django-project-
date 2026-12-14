"""Turn a numeric score into a letter, and letters into a GPA."""

from decimal import Decimal

# Points used when a GPA is calculated from letter grades.
GRADE_POINTS = {
    "A": Decimal("4.0"),
    "B": Decimal("3.0"),
    "C": Decimal("2.0"),
    "D": Decimal("1.0"),
    "F": Decimal("0.0"),
}


def letter_for_score(score):
    """Map a score from 0 to 100 onto A, B, C, D, or F."""
    score = Decimal(score)
    if score >= 90:
        return "A"
    if score >= 80:
        return "B"
    if score >= 70:
        return "C"
    if score >= 60:
        return "D"
    return "F"


def gpa_for_enrollments(enrollments):
    """
    Credit-weighted GPA.

    An enrollment with no grade yet is skipped.
    Returns None when the student has no graded courses.
    """
    total_points = Decimal("0")
    total_credits = 0

    for enrollment in enrollments:
        # A missing one-to-one related object raises AttributeError.
        # hasattr catches that and means "no grade yet".
        if not hasattr(enrollment, "grade"):
            continue
        credits = enrollment.course.credits
        total_points += GRADE_POINTS[enrollment.grade.letter] * credits
        total_credits += credits

    if total_credits == 0:
        return None
    return float(round(total_points / total_credits, 2))
