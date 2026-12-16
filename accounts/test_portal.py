from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from academics.models import Course, Department, Enrollment, Grade, Student


class StudentPortalTests(TestCase):
    def setUp(self):
        self.cs = Department.objects.create(name="Computer Science", code="CS")
        self.course = Course.objects.create(
            department=self.cs,
            code="CS101",
            title="Introduction to Programming",
            credits=4,
        )
        self.alice_user = User.objects.create_user(
            "alice",
            password="AlicePass123",
            first_name="Alice",
            last_name="Nguyen",
        )
        self.alice = Student.objects.create(
            user=self.alice_user,
            student_number="S1001",
            department=self.cs,
            enrollment_year=2024,
        )
        enrollment = Enrollment.objects.create(
            student=self.alice,
            course=self.course,
            semester="Fall",
            year=2025,
        )
        Grade.objects.create(enrollment=enrollment, score="92.00")
        self.staff = User.objects.create_user(
            "admin",
            password="AdminPass123",
            is_staff=True,
        )

    def test_student_login_shows_courses_and_grades(self):
        response = self.client.post(
            reverse("student_login"),
            {"username": "alice", "password": "AlicePass123"},
        )
        self.assertRedirects(response, reverse("student_dashboard"))

        dashboard = self.client.get(reverse("student_dashboard"))
        self.assertEqual(dashboard.status_code, 200)
        self.assertContains(dashboard, "Alice Nguyen")
        self.assertContains(dashboard, "CS101")
        self.assertContains(dashboard, "Introduction to Programming")
        self.assertContains(dashboard, "92")
        self.assertContains(dashboard, "A")
        self.assertContains(dashboard, "4.0")

    def test_dashboard_requires_login(self):
        response = self.client.get(reverse("student_dashboard"))
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse("student_login"), response["Location"])

    def test_staff_cannot_use_student_login(self):
        response = self.client.post(
            reverse("student_login"),
            {"username": "admin", "password": "AdminPass123"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "This login is for students only")
        self.assertFalse(response.wsgi_request.user.is_authenticated)

    def test_student_logout_ends_the_session(self):
        self.client.login(username="alice", password="AlicePass123")
        response = self.client.post(reverse("student_logout"))
        self.assertRedirects(response, reverse("student_login"))
        dashboard = self.client.get(reverse("student_dashboard"))
        self.assertEqual(dashboard.status_code, 302)
