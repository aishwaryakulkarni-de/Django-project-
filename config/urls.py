from django.contrib import admin
from django.urls import include, path

from config.views import home

admin.site.site_header = "Student Management"
admin.site.site_title = "Student Management"
admin.site.index_title = "School records"

urlpatterns = [
    path("", home, name="home"),
    path("admin/", admin.site.urls),
    path("student/", include("accounts.portal_urls")),
    path("api/auth/", include("accounts.urls")),
    path("api/", include("academics.urls")),
]
