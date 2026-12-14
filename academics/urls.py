from rest_framework.routers import DefaultRouter

from academics.views import (
    CourseViewSet,
    DepartmentViewSet,
    EnrollmentViewSet,
    GradeViewSet,
    StudentViewSet,
    TeacherViewSet,
)

router = DefaultRouter()
router.register("departments", DepartmentViewSet, basename="department")
router.register("teachers", TeacherViewSet, basename="teacher")
router.register("courses", CourseViewSet, basename="course")
router.register("students", StudentViewSet, basename="student")
router.register("enrollments", EnrollmentViewSet, basename="enrollment")
router.register("grades", GradeViewSet, basename="grade")

urlpatterns = router.urls
