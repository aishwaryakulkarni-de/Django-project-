from django.contrib.auth.models import User
from django.contrib.auth.password_validation import validate_password
from django.db import IntegrityError
from rest_framework import serializers

from academics.grading import gpa_for_enrollments
from academics.models import Course, Department, Enrollment, Grade, Student, Teacher


class DepartmentSerializer(serializers.ModelSerializer):
    course_count = serializers.IntegerField(read_only=True)
    student_count = serializers.IntegerField(read_only=True)

    class Meta:
        model = Department
        fields = ["id", "name", "code", "description", "course_count", "student_count"]

    def validate_code(self, value):
        return value.strip().upper()


class TeacherSerializer(serializers.ModelSerializer):
    department_name = serializers.CharField(source="department.name", read_only=True)
    department_code = serializers.CharField(source="department.code", read_only=True)
    course_count = serializers.IntegerField(read_only=True)

    class Meta:
        model = Teacher
        fields = [
            "id",
            "name",
            "email",
            "department",
            "department_code",
            "department_name",
            "course_count",
        ]


class CourseSerializer(serializers.ModelSerializer):
    department_name = serializers.CharField(source="department.name", read_only=True)
    department_code = serializers.CharField(source="department.code", read_only=True)
    teacher_name = serializers.CharField(source="teacher.name", read_only=True, allow_null=True)

    class Meta:
        model = Course
        fields = [
            "id",
            "code",
            "title",
            "credits",
            "description",
            "department",
            "department_code",
            "department_name",
            "teacher",
            "teacher_name",
        ]

    def validate_code(self, value):
        return value.strip().upper()

    def validate(self, attrs):
        department = attrs.get("department", getattr(self.instance, "department", None))
        if "teacher" in attrs:
            teacher = attrs["teacher"]
        else:
            teacher = getattr(self.instance, "teacher", None)
        if (
            teacher is not None
            and department is not None
            and teacher.department_id != department.id
        ):
            raise serializers.ValidationError(
                {"teacher": "The teacher must belong to the same department as the course."}
            )
        return attrs


class StudentSerializer(serializers.ModelSerializer):
    """Read-only shape used when listing or retrieving students."""

    username = serializers.CharField(source="user.username", read_only=True)
    email = serializers.EmailField(source="user.email", read_only=True)
    first_name = serializers.CharField(source="user.first_name", read_only=True)
    last_name = serializers.CharField(source="user.last_name", read_only=True)
    full_name = serializers.SerializerMethodField()
    department_name = serializers.CharField(source="department.name", read_only=True)
    department_code = serializers.CharField(source="department.code", read_only=True)
    gpa = serializers.SerializerMethodField()

    class Meta:
        model = Student
        fields = [
            "id",
            "student_number",
            "username",
            "email",
            "first_name",
            "last_name",
            "full_name",
            "department",
            "department_code",
            "department_name",
            "enrollment_year",
            "date_of_birth",
            "gpa",
        ]

    def get_full_name(self, obj):
        return obj.user.get_full_name()

    def get_gpa(self, obj):
        return gpa_for_enrollments(obj.enrollments.all())


class StudentWriteSerializer(serializers.ModelSerializer):
    """
    Staff create or edit a student and their login in one request.

    Password is write-only, so it is never sent back in the response.
    """

    username = serializers.CharField(required=False)
    password = serializers.CharField(write_only=True, required=False, min_length=8)
    email = serializers.EmailField(required=False)
    first_name = serializers.CharField(required=False)
    last_name = serializers.CharField(required=False)

    class Meta:
        model = Student
        fields = [
            "id",
            "student_number",
            "department",
            "enrollment_year",
            "date_of_birth",
            "username",
            "password",
            "email",
            "first_name",
            "last_name",
        ]

    def validate_student_number(self, value):
        return value.strip().upper()

    def validate_password(self, value):
        validate_password(value)
        return value

    def validate(self, attrs):
        if self.instance is None:
            missing = [
                field
                for field in ("username", "password", "email", "first_name", "last_name")
                if not attrs.get(field)
            ]
            if missing:
                raise serializers.ValidationError(
                    {field: "This field is required." for field in missing}
                )
        return attrs

    def create(self, validated_data):
        try:
            user = User.objects.create_user(
                username=validated_data.pop("username"),
                password=validated_data.pop("password"),
                email=validated_data.pop("email"),
                first_name=validated_data.pop("first_name"),
                last_name=validated_data.pop("last_name"),
            )
        except IntegrityError as exc:
            raise serializers.ValidationError(
                {"username": "A user with this username already exists."}
            ) from exc
        return Student.objects.create(user=user, **validated_data)

    def update(self, instance, validated_data):
        user = instance.user
        for field in ("username", "email", "first_name", "last_name"):
            if field in validated_data:
                setattr(user, field, validated_data.pop(field))
        password = validated_data.pop("password", None)
        if password:
            user.set_password(password)
        try:
            user.save()
        except IntegrityError as exc:
            raise serializers.ValidationError(
                {"username": "A user with this username already exists."}
            ) from exc
        return super().update(instance, validated_data)


class GradeBriefSerializer(serializers.ModelSerializer):
    class Meta:
        model = Grade
        fields = ["id", "score", "letter"]


class EnrollmentSerializer(serializers.ModelSerializer):
    # Optional so a student can omit it. The view then uses their own profile.
    # Staff must still send a student id.
    student = serializers.PrimaryKeyRelatedField(
        queryset=Student.objects.all(),
        required=False,
    )
    student_number = serializers.CharField(source="student.student_number", read_only=True)
    student_name = serializers.CharField(source="student.user.get_full_name", read_only=True)
    course_code = serializers.CharField(source="course.code", read_only=True)
    course_title = serializers.CharField(source="course.title", read_only=True)
    grade = serializers.SerializerMethodField()

    class Meta:
        model = Enrollment
        fields = [
            "id",
            "student",
            "student_number",
            "student_name",
            "course",
            "course_code",
            "course_title",
            "semester",
            "year",
            "grade",
        ]

    def get_grade(self, obj):
        if not hasattr(obj, "grade"):
            return None
        return GradeBriefSerializer(obj.grade).data


class GradeSerializer(serializers.ModelSerializer):
    letter = serializers.CharField(read_only=True)
    student = serializers.IntegerField(source="enrollment.student_id", read_only=True)
    student_number = serializers.CharField(
        source="enrollment.student.student_number",
        read_only=True,
    )
    student_name = serializers.CharField(
        source="enrollment.student.user.get_full_name",
        read_only=True,
    )
    course_code = serializers.CharField(source="enrollment.course.code", read_only=True)
    course_title = serializers.CharField(source="enrollment.course.title", read_only=True)
    semester = serializers.CharField(source="enrollment.semester", read_only=True)
    year = serializers.IntegerField(source="enrollment.year", read_only=True)

    class Meta:
        model = Grade
        fields = [
            "id",
            "enrollment",
            "student",
            "student_number",
            "student_name",
            "course_code",
            "course_title",
            "semester",
            "year",
            "score",
            "letter",
            "remarks",
            "graded_at",
        ]

    def validate_score(self, value):
        if value < 0 or value > 100:
            raise serializers.ValidationError("Score must be between 0 and 100.")
        return value
