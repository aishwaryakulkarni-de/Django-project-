"""
Server-rendered student pages.

These use Django session login (cookies), not JWT. The API at /api/auth/
still uses tokens. /admin/ stays for staff only.
"""

from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.db.models import Prefetch
from django.shortcuts import redirect, render
from django.urls import reverse
from django.views.decorators.http import require_http_methods

from academics.grading import gpa_for_enrollments
from academics.models import Enrollment, Student
from accounts.forms import StudentLoginForm


def _student_for_user(user):
    return (
        Student.objects.select_related("user", "department")
        .prefetch_related(
            Prefetch(
                "enrollments",
                queryset=Enrollment.objects.select_related(
                    "course",
                    "course__department",
                    "course__teacher",
                    "grade",
                ).order_by("-year", "semester", "course__code"),
            )
        )
        .filter(user=user)
        .first()
    )


@require_http_methods(["GET", "POST"])
def student_login(request):
    """GET/POST /student/login/ — session login for students only."""
    if request.user.is_authenticated and hasattr(request.user, "student_profile"):
        return redirect("student_dashboard")

    form = StudentLoginForm(request, data=request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.get_user()
        if not hasattr(user, "student_profile"):
            form.add_error(
                None,
                "This login is for students only. Staff should use the admin site.",
            )
        else:
            login(request, user)
            next_url = request.GET.get("next") or reverse("student_dashboard")
            return redirect(next_url)

    return render(
        request,
        "accounts/login.html",
        {
            "form": form,
            "title": "Student login",
        },
    )


@require_http_methods(["POST"])
def student_logout(request):
    """POST /student/logout/ — end the browser session."""
    logout(request)
    messages.success(request, "You have been logged out.")
    return redirect("student_login")


@login_required(login_url="student_login")
@require_http_methods(["GET"])
def student_dashboard(request):
    """GET /student/ — courses and grades for the signed-in student."""
    student = _student_for_user(request.user)
    if student is None:
        logout(request)
        messages.error(request, "No student profile is linked to this account.")
        return redirect("student_login")

    enrollments = list(student.enrollments.all())
    return render(
        request,
        "accounts/dashboard.html",
        {
            "title": "My courses",
            "student": student,
            "enrollments": enrollments,
            "gpa": gpa_for_enrollments(enrollments),
        },
    )
