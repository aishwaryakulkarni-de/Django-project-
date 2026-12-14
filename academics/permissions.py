from rest_framework.permissions import SAFE_METHODS, BasePermission


class IsStaffOrReadOnly(BasePermission):
    """
    Signed-in users may read. Only staff may create, update, or delete.

    Staff means Django's is_staff flag, which is also what unlocks /admin/.
    """

    def has_permission(self, request, view):
        user = request.user
        if not user or not user.is_authenticated:
            return False
        if request.method in SAFE_METHODS:
            return True
        return user.is_staff


class IsStaffOrStudentEnrollment(BasePermission):
    """
    Staff may manage every enrollment.

    A student may read their own enrollments, create an enrollment for
    themselves, and drop one of their own enrollments that has no grade yet.
    Changing an enrollment, and every grade write, stays staff-only.
    """

    def has_permission(self, request, view):
        user = request.user
        if not user or not user.is_authenticated:
            return False
        if request.method in SAFE_METHODS or user.is_staff:
            return True
        if request.method in ("POST", "DELETE"):
            return hasattr(user, "student_profile")
        return False

    def has_object_permission(self, request, view, obj):
        user = request.user
        if user.is_staff:
            return True
        if obj.student.user_id != user.id:
            return False
        if request.method in SAFE_METHODS:
            return True
        if request.method == "DELETE":
            return not hasattr(obj, "grade")
        return False
