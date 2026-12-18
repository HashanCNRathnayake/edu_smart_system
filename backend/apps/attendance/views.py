import base64
from django.db import transaction
from django.db.models import Count
from django.utils import timezone
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.exceptions import PermissionDenied, ValidationError, NotFound
from rest_framework.response import Response
from apps.timetable.models import ScheduledClass
from apps.courses.models import Enrolment
from apps.students.models import Student
from apps.students.numbering import find_student
from .models import Attendance


def identity(student):
    return {'student_number': student.student_number, 'name': f'{student.first_name} {student.last_name}', 'portrait': 'data:image/jpeg;base64,' + base64.b64encode(student.photo).decode() if student.photo else None, 'student_status': student.status}


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def lookup(request):
    # General lookup is distinct from attendance and never writes a record.
    if not request.user.has_perm('students.view_student'):
        raise PermissionDenied()
    student = find_student(Student.objects.all(), request.query_params.get('number', ''))
    if student is None:
        raise NotFound('Student not found.')
    return Response({**identity(student), 'enrolments': list(Enrolment.objects.filter(student=student).values('batch__code', 'status')), 'attendance': list(Attendance.objects.filter(student=student).values('status').annotate(total=Count('pk')))})


def classes_for(user):
    """Teachers never receive another teacher's class roster."""
    if not user.has_perm('attendance.view_attendance'):
        raise PermissionDenied()
    rows = ScheduledClass.objects.select_related('batch', 'teacher', 'classroom')
    if not (user.is_superuser or user.groups.filter(name='Administrative staff').exists()):
        rows = rows.filter(teacher__user=user, teacher__status='active')
    return rows


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def classes(request):
    rows = classes_for(request.user).order_by('-date', 'start_time', 'pk')
    return Response([{'id': c.pk, 'label': f'{c.date} {c.start_time:%H:%M} — {c.batch.code} — {c.classroom.name}', 'status': c.status} for c in rows])


@api_view(['GET', 'POST'])
@permission_classes([IsAuthenticated])
@transaction.atomic
def roster(request, pk):
    # Lock the class before checking and writing attendance to serialize API writes.
    rows = classes_for(request.user)
    if request.method == 'POST':
        rows = rows.select_for_update(of=('self',))
    c = rows.filter(pk=pk).first()
    if c is None:
        raise NotFound()
    eligible = Student.objects.filter(status='active', enrolment__batch=c.batch, enrolment__status='active', enrolment__enrolled_on__lte=c.date)
    if request.method == 'POST':
        if c.status != 'scheduled' or c.date > timezone.localdate():
            raise ValidationError('Attendance is allowed only for non-cancelled classes on or before today.')
        code = request.data.get('student_number')
        status = request.data.get('status')
        scan = request.data.get('scan', False)
        if not isinstance(code, str) or status not in Attendance.Status.values or not isinstance(scan, bool):
            raise ValidationError('Invalid attendance input.')
        student = find_student(eligible, code)
        if student is None:
            raise ValidationError('Student is not actively enrolled in this class.')
        record = Attendance.objects.filter(scheduled_class=c, student=student).first()
        if record and scan:
            return Response({'detail': 'Attendance already recorded.', 'student': identity(student), 'batch': c.batch.code, 'status': record.status})
        action = 'change' if record else 'add'
        if not request.user.has_perm(f'attendance.{action}_attendance'):
            raise PermissionDenied()
        Attendance.objects.update_or_create(scheduled_class=c, student=student, defaults={'status': status, 'marked_by': request.user})
        return Response({'detail': 'Attendance saved.', 'student': identity(student), 'batch': c.batch.code, 'status': status})
    records = {a.student_id: a for a in Attendance.objects.filter(scheduled_class=c)}
    # Preserve historical records even if a student later becomes inactive.
    students = Student.objects.filter(pk__in=eligible.values('pk')) | Student.objects.filter(pk__in=records.keys())
    return Response([{'student_number': s.student_number, 'name': f'{s.first_name} {s.last_name}', 'status': records[s.pk].status if s.pk in records else None} for s in students.order_by('student_number')])


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def summary(request):
    rows = Attendance.objects.filter(scheduled_class__in=classes_for(request.user).filter(date=timezone.localdate(), status='scheduled'))
    counts = {r['status']: r['total'] for r in rows.values('status').annotate(total=Count('pk'))}
    return Response({'present': counts.get('present', 0), 'late': counts.get('late', 0), 'absent': counts.get('absent', 0), 'excused': counts.get('excused', 0)})
