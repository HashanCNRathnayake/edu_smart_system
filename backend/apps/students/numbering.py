from django.db import transaction
from django.db.models import Q
from .models import Student, StudentNumberCounter, LegacyStudentNumber


def find_student(rows, number):
    return rows.filter(Q(student_number=number.strip()) | Q(legacystudentnumber__number=number.strip())).distinct().first()


@transaction.atomic
def create_student(data):
    # The initialization command must run before registration is enabled.
    counter = StudentNumberCounter.objects.select_for_update().get(pk=1)
    counter.last_number += 1
    while LegacyStudentNumber.objects.filter(number=f'STU-{counter.last_number:05d}').exists():
        counter.last_number += 1
    counter.save(update_fields=['last_number'])
    return Student.objects.create(student_number=f'STU-{counter.last_number:05d}', **data)
