from django.contrib.auth.models import User
from django.core.management.base import BaseCommand

from academics.models import Course, Department, Enrollment, Grade, Student, Teacher


class Command(BaseCommand):
    help = "Load demo departments, teachers, courses, students, enrollments, and grades."

    def handle(self, *args, **options):
        admin = self._user(
            "admin",
            "AdminPass123",
            email="admin@school.test",
            first_name="School",
            last_name="Admin",
            is_staff=True,
            is_superuser=True,
        )
        alice_user = self._user(
            "alice",
            "AlicePass123",
            email="alice@school.test",
            first_name="Alice",
            last_name="Nguyen",
        )
        bob_user = self._user(
            "bob",
            "BobPass12345",
            email="bob@school.test",
            first_name="Bob",
            last_name="Patel",
        )

        computer_science = self._department(
            "CS",
            "Computer Science",
            "Programming, systems, and software.",
        )
        mathematics = self._department(
            "MATH",
            "Mathematics",
            "Calculus, algebra, and statistics.",
        )

        meera = self._teacher("Meera Shah", "meera.shah@school.test", computer_science)
        arun = self._teacher("Arun Iyer", "arun.iyer@school.test", mathematics)

        intro = self._course(
            computer_science,
            "CS101",
            "Introduction to Programming",
            4,
            "Variables, control flow, and functions.",
        )
        structures = self._course(
            computer_science,
            "CS201",
            "Data Structures",
            4,
            "Lists, trees, maps, and when to use them.",
        )
        calculus = self._course(
            mathematics,
            "MATH101",
            "Calculus I",
            3,
            "Limits, derivatives, and an introduction to integrals.",
        )
        self._assign_teacher(intro, meera)
        self._assign_teacher(structures, meera)
        self._assign_teacher(calculus, arun)

        alice = self._student(alice_user, "S1001", computer_science, 2024)
        bob = self._student(bob_user, "S1002", mathematics, 2023)

        self._enroll(alice, structures, "Spring", 2026)
        alice_cs = self._enroll(alice, intro, "Fall", 2025)
        alice_math = self._enroll(alice, calculus, "Fall", 2025)
        bob_math = self._enroll(bob, calculus, "Fall", 2025)
        self._enroll(bob, intro, "Fall", 2025)

        self._grade(alice_cs, "92.00", "Strong first projects.")
        self._grade(alice_math, "78.50", "")
        self._grade(bob_math, "88.00", "Solid exam performance.")

        self.stdout.write(self.style.SUCCESS("Demo data is ready."))
        self.stdout.write(f"  Admin login:   {admin.username} / AdminPass123")
        self.stdout.write(f"  Student login: {alice_user.username} / AlicePass123")
        self.stdout.write(f"  Student login: {bob_user.username} / BobPass12345")

    def _user(self, username, password, **extra):
        user, created = User.objects.get_or_create(
            username=username,
            defaults=extra,
        )
        if created:
            user.set_password(password)
            user.save()
        return user

    def _department(self, code, name, description):
        department, _ = Department.objects.get_or_create(
            code=code,
            defaults={"name": name, "description": description},
        )
        return department

    def _teacher(self, name, email, department):
        teacher, _ = Teacher.objects.get_or_create(
            email=email,
            defaults={"name": name, "department": department},
        )
        return teacher

    def _assign_teacher(self, course, teacher):
        if course.teacher_id != teacher.id:
            course.teacher = teacher
            course.save(update_fields=["teacher"])

    def _course(self, department, code, title, credits, description):
        course, _ = Course.objects.get_or_create(
            code=code,
            defaults={
                "department": department,
                "title": title,
                "credits": credits,
                "description": description,
            },
        )
        return course

    def _student(self, user, student_number, department, year):
        student, _ = Student.objects.get_or_create(
            user=user,
            defaults={
                "student_number": student_number,
                "department": department,
                "enrollment_year": year,
            },
        )
        return student

    def _enroll(self, student, course, semester, year):
        enrollment, _ = Enrollment.objects.get_or_create(
            student=student,
            course=course,
            semester=semester,
            year=year,
        )
        return enrollment

    def _grade(self, enrollment, score, remarks):
        Grade.objects.get_or_create(
            enrollment=enrollment,
            defaults={"score": score, "remarks": remarks},
        )
