from django.contrib import admin
from .models import Teacher


@admin.register(Teacher)
class TeacherAdmin(admin.ModelAdmin):
    list_display = ('teacher_number', 'first_name', 'last_name', 'status', 'employment_type')
    search_fields = ('first_name', 'last_name', 'email')
    list_filter = ('status', 'employment_type')
