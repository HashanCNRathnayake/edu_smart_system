import uuid
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from apps.students.models import Student, StudentNumberCounter, LegacyStudentNumber

class Command(BaseCommand):
    help = 'One-time student number conversion; stop application writes first.'

    @transaction.atomic
    def handle(self, *args, **options):
        if StudentNumberCounter.objects.filter(pk=1).exists():
            self.stdout.write('Already initialized; no changes made.')
            return
        rows = list(Student.objects.select_for_update().order_by('created_at', 'pk'))
        mapping = {s.student_number: s.pk for s in rows}
        for i, s in enumerate(rows, 1):
            target = f'STU-{i:05d}'
            if target in mapping and mapping[target] != s.pk:
                raise CommandError('Existing standardized number conflicts with registration order. No changes made.')
        for s in rows:
            LegacyStudentNumber.objects.create(number=s.student_number, student=s)
            Student.objects.filter(pk=s.pk).update(student_number='TMP-'+uuid.uuid4().hex[:26])
        for i, s in enumerate(rows, 1):
            Student.objects.filter(pk=s.pk).update(student_number=f'STU-{i:05d}')
        StudentNumberCounter.objects.create(pk=1, last_number=len(rows))
        self.stdout.write(self.style.SUCCESS(f'Standardized {len(rows)} students.'))
