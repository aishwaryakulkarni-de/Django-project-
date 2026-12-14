from decimal import Decimal

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models

from academics.grading import letter_for_score


class Department(models.Model):
    """A school department, such as Computer Science or Mathematics."""

    name = models.CharField(max_length=120, unique=True)
    code = models.CharField(max_length=10, unique=True)
    description = models.TextField(blank=True)

    class Meta:
        ordering = ["code"]

    def save(self, *args, **kwargs):
        self.code = self.code.strip().upper()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.code} — {self.name}"


class Teacher(models.Model):
    """A teacher who belongs to one department and may teach its courses."""

    name = models.CharField(max_length=120)
    email = models.EmailField(unique=True)
    department = models.ForeignKey(
        Department,
        on_delete=models.PROTECT,
        related_name="teachers",
    )

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class Course(models.Model):
    """A course offered by one department, optionally taught by one teacher."""

    department = models.ForeignKey(
        Department,
        on_delete=models.PROTECT,
        related_name="courses",
    )
    teacher = models.ForeignKey(
        Teacher,
        on_delete=models.PROTECT,
        related_name="courses",
        null=True,
        blank=True,
    )
    code = models.CharField(max_length=20, unique=True)
    title = models.CharField(max_length=200)
    credits = models.PositiveSmallIntegerField(
        default=3,
        validators=[MinValueValidator(1), MaxValueValidator(6)],
    )
    description = models.TextField(blank=True)

    class Meta:
        ordering = ["code"]

    def clean(self):
        super().clean()
        if (
            self.teacher_id
            and self.department_id
            and self.teacher.department_id != self.department_id
        ):
            raise ValidationError(
                {"teacher": "The teacher must belong to the same department as the course."}
            )

    def save(self, *args, **kwargs):
        self.code = self.code.strip().upper()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.code} {self.title}"


class Student(models.Model):
    """
    Profile for a learner.

    Login details live on Django's User. This model holds school data
    and points at that user with a one-to-one link.
    """

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="student_profile",
    )
    student_number = models.CharField(max_length=20, unique=True)
    department = models.ForeignKey(
        Department,
        on_delete=models.PROTECT,
        related_name="students",
    )
    enrollment_year = models.PositiveIntegerField(
        validators=[MinValueValidator(2000), MaxValueValidator(2100)],
    )
    date_of_birth = models.DateField(null=True, blank=True)

    class Meta:
        ordering = ["student_number"]

    def save(self, *args, **kwargs):
        self.student_number = self.student_number.strip().upper()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.student_number} {self.user.get_full_name()}".strip()


class Enrollment(models.Model):
    """A student taking one course in a given term."""

    class Semester(models.TextChoices):
        FALL = "Fall", "Fall"
        SPRING = "Spring", "Spring"
        SUMMER = "Summer", "Summer"

    student = models.ForeignKey(
        Student,
        on_delete=models.CASCADE,
        related_name="enrollments",
    )
    course = models.ForeignKey(
        Course,
        on_delete=models.PROTECT,
        related_name="enrollments",
    )
    semester = models.CharField(max_length=10, choices=Semester.choices)
    year = models.PositiveIntegerField(
        validators=[MinValueValidator(2000), MaxValueValidator(2100)],
    )

    class Meta:
        ordering = ["-year", "semester", "course__code"]
        constraints = [
            models.UniqueConstraint(
                fields=["student", "course", "semester", "year"],
                name="unique_enrollment_per_term",
            )
        ]

    def __str__(self):
        return f"{self.student.student_number} · {self.course.code} · {self.semester} {self.year}"


class Grade(models.Model):
    """The score for one enrollment. The letter is calculated, not typed in."""

    enrollment = models.OneToOneField(
        Enrollment,
        on_delete=models.CASCADE,
        related_name="grade",
    )
    score = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0")), MaxValueValidator(Decimal("100"))],
    )
    letter = models.CharField(max_length=1, editable=False)
    remarks = models.CharField(max_length=255, blank=True)
    graded_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-graded_at"]

    def save(self, *args, **kwargs):
        self.letter = letter_for_score(self.score)
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.enrollment} · {self.score} ({self.letter})"
