from django.contrib import admin
from .models import Classroom, ScheduledClass

admin.site.register(Classroom)


@admin.register(ScheduledClass)
class ScheduledClassAdmin(admin.ModelAdmin):
    list_display = ('batch', 'teacher', 'classroom', 'date', 'start_time', 'status')

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
