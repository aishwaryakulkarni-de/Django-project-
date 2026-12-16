from django.urls import path

from accounts import portal_views

urlpatterns = [
    path("login/", portal_views.student_login, name="student_login"),
    path("logout/", portal_views.student_logout, name="student_logout"),
    path("", portal_views.student_dashboard, name="student_dashboard"),
]
