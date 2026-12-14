from django.contrib import admin

from academics.models import Course, Department, Enrollment, Grade, Student


class CourseInline(admin.TabularInline):
    model = Course
    extra = 0


@admin.register(Department)
class DepartmentAdmin(admin.ModelAdmin):
    list_display = ("code", "name")
    search_fields = ("code", "name")
    inlines = [CourseInline]


@admin.register(Course)
class CourseAdmin(admin.ModelAdmin):
    list_display = ("code", "title", "credits", "department")
    list_filter = ("department", "credits")
    search_fields = ("code", "title")


@admin.register(Student)
class StudentAdmin(admin.ModelAdmin):
    list_display = ("student_number", "user", "department", "enrollment_year")
    list_filter = ("department", "enrollment_year")
    search_fields = (
        "student_number",
        "user__username",
        "user__first_name",
        "user__last_name",
        "user__email",
    )


class GradeInline(admin.StackedInline):
    model = Grade
    extra = 0
    readonly_fields = ("letter", "graded_at")


@admin.register(Enrollment)
class EnrollmentAdmin(admin.ModelAdmin):
    list_display = ("student", "course", "semester", "year")
    list_filter = ("semester", "year", "course__department")
    search_fields = ("student__student_number", "course__code", "course__title")
    inlines = [GradeInline]


@admin.register(Grade)
class GradeAdmin(admin.ModelAdmin):
    list_display = ("enrollment", "score", "letter", "graded_at")
    list_filter = ("letter",)
    search_fields = ("enrollment__student__student_number", "enrollment__course__code")
    readonly_fields = ("letter", "graded_at")
