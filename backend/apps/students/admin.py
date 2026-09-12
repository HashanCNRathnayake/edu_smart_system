from django.contrib import admin

from .models import Student


@admin.register(Student)
class StudentAdmin(admin.ModelAdmin):
    list_display = [
        "student_number",
        "first_name",
        "last_name",
        "status",
        "created_at",
    ]

    search_fields = [
        "student_number",
        "first_name",
        "last_name",
        "email",
        "phone",
    ]

    list_filter = [
        "status",
        "created_at",
    ]

    readonly_fields = [
        "id",
        "created_at",
        "updated_at",
    ]