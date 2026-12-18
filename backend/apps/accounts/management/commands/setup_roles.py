from django.core.management.base import BaseCommand
from django.contrib.auth.models import Group, Permission


class Command(BaseCommand):
    help = 'Create initial institutional groups and grant administrative staff student permissions.'

    def handle(self, *args, **options):
        for name in ('Administrative staff', 'Teacher', 'Accountant'):
            group, _ = Group.objects.get_or_create(name=name)
            if name == 'Accountant':
                group.permissions.add(*Permission.objects.filter(content_type__app_label='payroll', codename__in=['view_payroll','add_payroll','change_payroll','view_salaryrate','add_salaryrate','change_salaryrate']))
            if name in ('Administrative staff', 'Accountant'):
                group.permissions.add(*Permission.objects.filter(content_type__app_label='payments', codename__in=['view_invoice','add_invoice','view_payment','add_payment']))
            if name in ('Administrative staff', 'Teacher'):
                group.permissions.add(*Permission.objects.filter(content_type__app_label='attendance', codename__in=['view_attendance', 'add_attendance', 'change_attendance']))
            if name == 'Administrative staff':
                group.permissions.add(*Permission.objects.filter(content_type__app_label='students',
                    codename__in=['view_student', 'add_student', 'change_student']))
                group.permissions.add(*Permission.objects.filter(content_type__app_label='teachers',
                    codename__in=['view_teacher', 'add_teacher', 'change_teacher']))
                group.permissions.add(*Permission.objects.filter(content_type__app_label='courses', codename__in=[f'{action}_{model}' for action in ('view', 'add', 'change') for model in ('course', 'batch', 'enrolment')]))
                group.permissions.add(*Permission.objects.filter(content_type__app_label="timetable", codename__in=[f"{action}_{model}" for action in ("view", "add", "change") for model in ("classroom", "scheduledclass")]))
        self.stdout.write(self.style.SUCCESS('Groups ready. Assign users in Django admin.'))
