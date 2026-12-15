"""
django-filter FilterSets for list endpoints.

Before this file, CourseViewSet and GradeViewSet read query params by hand
in get_queryset. FilterSets declare the same rules once, validate input, and
keep the view focused on permissions and related objects.
"""

import django_filters

from academics.models import Course, Grade


class CourseFilter(django_filters.FilterSet):
    """
    Examples:
      /api/courses/?department=1
      /api/courses/?teacher=2
    """

    department = django_filters.NumberFilter(field_name="department_id")
    teacher = django_filters.NumberFilter(field_name="teacher_id")

    class Meta:
        model = Course
        fields = ["department", "teacher"]


class GradeFilter(django_filters.FilterSet):
    """
    Examples:
      /api/grades/?letter=A
      /api/grades/?score_min=80
      /api/grades/?student=1
      /api/grades/?course=2
    """

    letter = django_filters.CharFilter(field_name="letter", lookup_expr="iexact")
    score_min = django_filters.NumberFilter(field_name="score", lookup_expr="gte")
    student = django_filters.NumberFilter(field_name="enrollment__student_id")
    course = django_filters.NumberFilter(field_name="enrollment__course_id")

    class Meta:
        model = Grade
        fields = ["letter", "score_min", "student", "course"]
