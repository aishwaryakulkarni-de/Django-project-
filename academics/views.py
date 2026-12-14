from django.db.models import Count, Prefetch
from django.shortcuts import get_object_or_404
from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.filters import OrderingFilter, SearchFilter
from rest_framework.response import Response

from academics.models import Course, Department, Enrollment, Grade, Student, Teacher
from academics.permissions import IsStaffOrReadOnly, IsStaffOrStudentEnrollment
from academics.serializers import (
    CourseSerializer,
    DepartmentSerializer,
    TeacherSerializer,
    EnrollmentSerializer,
    GradeSerializer,
    StudentSerializer,
    StudentWriteSerializer,
)


def _visible_to_student(queryset, user, student_lookup):
    """Staff see every row. A student sees only rows tied to their profile."""
    if user.is_staff:
        return queryset
    return queryset.filter(**{student_lookup: user})


class DepartmentViewSet(viewsets.ModelViewSet):
    serializer_class = DepartmentSerializer
    permission_classes = [IsStaffOrReadOnly]
    filter_backends = [SearchFilter, OrderingFilter]
    search_fields = ["name", "code"]
    ordering_fields = ["name", "code"]

    def get_queryset(self):
        # Counts are annotations so the list page does not query per row.
        return (
            Department.objects.annotate(
                course_count=Count("courses", distinct=True),
                student_count=Count("students", distinct=True),
            ).order_by("code")
        )

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        department = serializer.save()
        department = self.get_queryset().get(pk=department.pk)
        return Response(self.get_serializer(department).data, status=201)

    def update(self, request, *args, **kwargs):
        partial = kwargs.pop("partial", False)
        instance = self.get_object()
        serializer = self.get_serializer(instance, data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)
        department = serializer.save()
        department = self.get_queryset().get(pk=department.pk)
        return Response(self.get_serializer(department).data)


class TeacherViewSet(viewsets.ModelViewSet):
    serializer_class = TeacherSerializer
    permission_classes = [IsStaffOrReadOnly]
    filter_backends = [SearchFilter, OrderingFilter]
    search_fields = ["name", "email", "department__name", "department__code"]
    ordering_fields = ["name", "email"]

    def get_queryset(self):
        queryset = (
            Teacher.objects.select_related("department")
            .annotate(course_count=Count("courses", distinct=True))
            .order_by("name")
        )
        department = self.request.query_params.get("department")
        if department:
            queryset = queryset.filter(department_id=department)
        return queryset

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        teacher = serializer.save()
        teacher = self.get_queryset().get(pk=teacher.pk)
        return Response(self.get_serializer(teacher).data, status=201)

    def update(self, request, *args, **kwargs):
        partial = kwargs.pop("partial", False)
        instance = self.get_object()
        serializer = self.get_serializer(instance, data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)
        teacher = serializer.save()
        teacher = self.get_queryset().get(pk=teacher.pk)
        return Response(self.get_serializer(teacher).data)


class CourseViewSet(viewsets.ModelViewSet):
    serializer_class = CourseSerializer
    permission_classes = [IsStaffOrReadOnly]
    filter_backends = [SearchFilter, OrderingFilter]
    search_fields = ["code", "title", "department__name", "department__code", "teacher__name"]
    ordering_fields = ["code", "title", "credits"]

    def get_queryset(self):
        queryset = Course.objects.select_related("department", "teacher")
        department = self.request.query_params.get("department")
        teacher = self.request.query_params.get("teacher")
        if department:
            queryset = queryset.filter(department_id=department)
        if teacher:
            queryset = queryset.filter(teacher_id=teacher)
        return queryset


class StudentViewSet(viewsets.ModelViewSet):
    permission_classes = [IsStaffOrReadOnly]
    filter_backends = [SearchFilter, OrderingFilter]
    search_fields = [
        "student_number",
        "user__username",
        "user__first_name",
        "user__last_name",
        "user__email",
    ]
    ordering_fields = ["student_number", "enrollment_year"]

    def get_queryset(self):
        queryset = Student.objects.select_related("user", "department").prefetch_related(
            Prefetch(
                "enrollments",
                queryset=Enrollment.objects.select_related("course", "grade"),
            )
        )
        queryset = _visible_to_student(queryset, self.request.user, "user")
        department = self.request.query_params.get("department")
        if department:
            queryset = queryset.filter(department_id=department)
        return queryset

    def get_serializer_class(self):
        if self.action in ("create", "update", "partial_update"):
            return StudentWriteSerializer
        return StudentSerializer

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        student = serializer.save()
        student = self.get_queryset().get(pk=student.pk)
        return Response(StudentSerializer(student).data, status=201)

    def update(self, request, *args, **kwargs):
        partial = kwargs.pop("partial", False)
        instance = self.get_object()
        serializer = self.get_serializer(instance, data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)
        student = serializer.save()
        student = self.get_queryset().get(pk=student.pk)
        return Response(StudentSerializer(student).data)

    @action(detail=False, methods=["get"])
    def me(self, request):
        """The signed-in user's student profile."""
        queryset = Student.objects.select_related("user", "department").prefetch_related(
            Prefetch(
                "enrollments",
                queryset=Enrollment.objects.select_related("course", "grade"),
            )
        )
        student = get_object_or_404(queryset, user=request.user)
        return Response(StudentSerializer(student).data)


class EnrollmentViewSet(viewsets.ModelViewSet):
    serializer_class = EnrollmentSerializer
    permission_classes = [IsStaffOrStudentEnrollment]
    filter_backends = [OrderingFilter]
    ordering_fields = ["year", "semester"]

    def create(self, request, *args, **kwargs):
        data = request.data.copy()
        # Unique-constraint validation requires a student id. A student may
        # omit it, so fill in their own profile before validation.
        if not request.user.is_staff and not data.get("student"):
            profile = getattr(request.user, "student_profile", None)
            if profile is not None:
                data["student"] = profile.pk
        serializer = self.get_serializer(data=data)
        serializer.is_valid(raise_exception=True)
        self.perform_create(serializer)
        headers = self.get_success_headers(serializer.data)
        return Response(serializer.data, status=201, headers=headers)

    def perform_create(self, serializer):
        user = self.request.user
        if user.is_staff:
            if serializer.validated_data.get("student") is None:
                raise ValidationError({"student": "This field is required."})
            serializer.save()
            return

        profile = getattr(user, "student_profile", None)
        if profile is None:
            raise PermissionDenied("This account has no student profile.")
        requested = serializer.validated_data.get("student")
        if requested is not None and requested.pk != profile.pk:
            raise PermissionDenied("You can enroll only yourself.")
        serializer.save(student=profile)

    def get_queryset(self):
        queryset = Enrollment.objects.select_related(
            "student__user",
            "student__department",
            "course__department",
            "grade",
        )
        queryset = _visible_to_student(queryset, self.request.user, "student__user")
        student = self.request.query_params.get("student")
        course = self.request.query_params.get("course")
        if student:
            queryset = queryset.filter(student_id=student)
        if course:
            queryset = queryset.filter(course_id=course)
        return queryset


class GradeViewSet(viewsets.ModelViewSet):
    serializer_class = GradeSerializer
    permission_classes = [IsStaffOrReadOnly]
    filter_backends = [SearchFilter, OrderingFilter]
    search_fields = [
        "enrollment__student__student_number",
        "enrollment__course__code",
        "letter",
    ]
    ordering_fields = ["score", "letter", "graded_at"]

    def get_queryset(self):
        queryset = Grade.objects.select_related(
            "enrollment__student__user",
            "enrollment__course",
        )
        queryset = _visible_to_student(
            queryset,
            self.request.user,
            "enrollment__student__user",
        )
        student = self.request.query_params.get("student")
        course = self.request.query_params.get("course")
        letter = self.request.query_params.get("letter")
        if student:
            queryset = queryset.filter(enrollment__student_id=student)
        if course:
            queryset = queryset.filter(enrollment__course_id=course)
        if letter:
            queryset = queryset.filter(letter__iexact=letter)
        return queryset

    @action(detail=False, methods=["get"])
    def me(self, request):
        """Grades for the signed-in student, paginated like the main list."""
        grades = self.get_queryset().filter(enrollment__student__user=request.user)
        page = self.paginate_queryset(grades)
        serializer = self.get_serializer(page, many=True)
        return self.get_paginated_response(serializer.data)
