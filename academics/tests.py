from django.contrib.auth.models import User
from rest_framework import status
from rest_framework.test import APITestCase

from academics.models import Course, Department, Enrollment, Grade, Student, Teacher


class SchoolApiTests(APITestCase):
    def setUp(self):
        self.staff = User.objects.create_user(
            "staff",
            password="StaffPass123",
            is_staff=True,
        )
        self.cs = Department.objects.create(name="Computer Science", code="CS")
        self.math = Department.objects.create(name="Mathematics", code="MATH")
        self.course = Course.objects.create(
            department=self.cs,
            code="CS101",
            title="Introduction to Programming",
            credits=4,
        )
        self.calculus = Course.objects.create(
            department=self.math,
            code="MATH101",
            title="Calculus I",
            credits=3,
        )
        self.alice = self._student("alice", "AlicePass123", "S1001", self.cs, "Alice", "Nguyen")
        self.bob = self._student("bob", "BobPass12345", "S1002", self.math, "Bob", "Patel")

    def _student(self, username, password, number, department, first_name, last_name):
        user = User.objects.create_user(
            username,
            password=password,
            first_name=first_name,
            last_name=last_name,
        )
        return Student.objects.create(
            user=user,
            student_number=number,
            department=department,
            enrollment_year=2024,
        )

    def _login(self, username, password):
        token = self.client.post(
            "/api/auth/token/",
            {"username": username, "password": password},
            format="json",
        )
        self.assertEqual(token.status_code, status.HTTP_200_OK)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {token.data['access']}")

    def test_anonymous_request_is_rejected(self):
        response = self.client.get("/api/departments/")
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_student_can_read_but_not_create_a_department(self):
        self._login("alice", "AlicePass123")
        listing = self.client.get("/api/departments/")
        self.assertEqual(listing.status_code, status.HTTP_200_OK)
        self.assertEqual(listing.data["count"], 2)

        created = self.client.post(
            "/api/departments/",
            {"name": "Physics", "code": "phy", "description": ""},
            format="json",
        )
        self.assertEqual(created.status_code, status.HTTP_403_FORBIDDEN)

    def test_staff_creates_a_department_and_code_is_uppercased(self):
        self._login("staff", "StaffPass123")
        response = self.client.post(
            "/api/departments/",
            {"name": "Physics", "code": "phy", "description": "Mechanics and waves."},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["code"], "PHY")
        self.assertEqual(response.data["course_count"], 0)

    def test_student_only_sees_their_own_record(self):
        self._login("alice", "AlicePass123")
        listing = self.client.get("/api/students/")
        self.assertEqual(listing.data["count"], 1)
        self.assertEqual(listing.data["results"][0]["student_number"], "S1001")

        hidden = self.client.get(f"/api/students/{self.bob.id}/")
        self.assertEqual(hidden.status_code, status.HTTP_404_NOT_FOUND)

        me = self.client.get("/api/students/me/")
        self.assertEqual(me.status_code, status.HTTP_200_OK)
        self.assertEqual(me.data["full_name"], "Alice Nguyen")
        self.assertIsNone(me.data["gpa"])

    def test_grade_letter_and_gpa(self):
        self._login("staff", "StaffPass123")
        enrollment = self.client.post(
            "/api/enrollments/",
            {
                "student": self.alice.id,
                "course": self.course.id,
                "semester": "Fall",
                "year": 2025,
            },
            format="json",
        )
        self.assertEqual(enrollment.status_code, status.HTTP_201_CREATED)

        duplicate = self.client.post(
            "/api/enrollments/",
            {
                "student": self.alice.id,
                "course": self.course.id,
                "semester": "Fall",
                "year": 2025,
            },
            format="json",
        )
        self.assertEqual(duplicate.status_code, status.HTTP_400_BAD_REQUEST)

        grade = self.client.post(
            "/api/grades/",
            {"enrollment": enrollment.data["id"], "score": 92, "remarks": "Nice work"},
            format="json",
        )
        self.assertEqual(grade.status_code, status.HTTP_201_CREATED)
        self.assertEqual(grade.data["letter"], "A")

        second = Enrollment.objects.create(
            student=self.alice,
            course=self.calculus,
            semester="Fall",
            year=2025,
        )
        Grade.objects.create(enrollment=second, score="78.50")

        self._login("alice", "AlicePass123")
        me = self.client.get("/api/students/me/")
        # 4 credits of A (16) and 3 credits of C (6) => 22 / 7 = 3.14
        self.assertEqual(me.data["gpa"], 3.14)

        grades = self.client.get("/api/grades/me/")
        self.assertEqual(grades.data["count"], 2)
        letters = {row["letter"] for row in grades.data["results"]}
        self.assertEqual(letters, {"A", "C"})

        self._login("bob", "BobPass12345")
        bob_grades = self.client.get("/api/grades/")
        self.assertEqual(bob_grades.data["count"], 0)

    def test_score_above_100_is_rejected(self):
        enrollment = Enrollment.objects.create(
            student=self.alice,
            course=self.course,
            semester="Spring",
            year=2026,
        )
        self._login("staff", "StaffPass123")
        response = self.client.post(
            "/api/grades/",
            {"enrollment": enrollment.id, "score": 150},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_student_can_read_but_not_create_a_teacher(self):
        Teacher.objects.create(
            name="Meera Shah",
            email="meera.shah@school.test",
            department=self.cs,
        )
        self._login("alice", "AlicePass123")
        listing = self.client.get("/api/teachers/")
        self.assertEqual(listing.status_code, status.HTTP_200_OK)
        self.assertEqual(listing.data["count"], 1)
        self.assertEqual(listing.data["results"][0]["name"], "Meera Shah")

        created = self.client.post(
            "/api/teachers/",
            {
                "name": "Arun Iyer",
                "email": "arun.iyer@school.test",
                "department": self.math.id,
            },
            format="json",
        )
        self.assertEqual(created.status_code, status.HTTP_403_FORBIDDEN)

    def test_staff_creates_a_teacher_and_assigns_them_to_a_course(self):
        self._login("staff", "StaffPass123")
        created = self.client.post(
            "/api/teachers/",
            {
                "name": "Meera Shah",
                "email": "meera.shah@school.test",
                "department": self.cs.id,
            },
            format="json",
        )
        self.assertEqual(created.status_code, status.HTTP_201_CREATED)
        self.assertEqual(created.data["department_code"], "CS")
        self.assertEqual(created.data["course_count"], 0)

        assigned = self.client.patch(
            f"/api/courses/{self.course.id}/",
            {"teacher": created.data["id"]},
            format="json",
        )
        self.assertEqual(assigned.status_code, status.HTTP_200_OK)
        self.assertEqual(assigned.data["teacher"], created.data["id"])
        self.assertEqual(assigned.data["teacher_name"], "Meera Shah")

        detail = self.client.get(f"/api/teachers/{created.data['id']}/")
        self.assertEqual(detail.data["course_count"], 1)

    def test_teacher_from_another_department_is_rejected(self):
        teacher = Teacher.objects.create(
            name="Arun Iyer",
            email="arun.iyer@school.test",
            department=self.math,
        )
        self._login("staff", "StaffPass123")
        response = self.client.patch(
            f"/api/courses/{self.course.id}/",
            {"teacher": teacher.id},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.course.refresh_from_db()
        self.assertIsNone(self.course.teacher_id)

    def test_course_search(self):
        self._login("alice", "AlicePass123")
        response = self.client.get("/api/courses/?search=calculus")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 1)
        self.assertEqual(response.data["results"][0]["code"], "MATH101")
