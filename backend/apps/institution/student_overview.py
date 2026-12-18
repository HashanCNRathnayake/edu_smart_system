"""Read-only student profile aggregates; each section has its own permission gate."""
from decimal import Decimal
from django.db.models import Count, Sum
from django.shortcuts import get_object_or_404
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.exceptions import PermissionDenied
from rest_framework.response import Response
from apps.students.models import Student
from apps.courses.models import Enrolment
from apps.attendance.models import Attendance
from apps.attendance.views import classes_for
from apps.payments.models import Invoice


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def overview(request, pk):
    user = request.user
    if not user.has_perm('students.view_student'):
        raise PermissionDenied()
    student = get_object_or_404(Student, pk=pk)
    result = {'enrolments': None, 'attendance': None, 'finance': None}
    if user.has_perm('courses.view_enrolment'):
        rows = Enrolment.objects.filter(student=student).select_related('batch__course').order_by('-enrolled_on', 'pk')
        result['enrolments'] = {'count': rows.count(), 'recent': [
            {'batch': e.batch.code, 'course': e.batch.course.name, 'status': e.status, 'date': e.enrolled_on}
            for e in rows[:20]]}
    if user.has_perm('attendance.view_attendance'):
        rows = Attendance.objects.filter(student=student, scheduled_class__in=classes_for(user))
        counts = {key: 0 for key in ('present', 'late', 'absent', 'excused')}
        for row in rows.values('status').annotate(total=Count('pk')):
            counts[row['status']] = row['total']
        result['attendance'] = counts
    if user.has_perms(('payments.view_invoice', 'payments.view_payment')):
        rows = Invoice.objects.filter(enrolment__student=student).select_related('enrolment__batch').annotate(paid=Sum('payments__amount')).order_by('-pk')
        zero = Decimal('0.00')
        # Aggregate once per invoice; joining payments must not multiply invoice amounts.
        billed = paid = zero
        recent = []
        for invoice in rows.iterator():
            received = invoice.paid or zero
            billed += invoice.amount
            paid += received
            if len(recent) < 20:
                recent.append({'number': f'INV-{invoice.pk:05d}', 'batch': invoice.enrolment.batch.code,
                               'amount': str(invoice.amount), 'paid': str(received), 'balance': str(invoice.amount-received)})
        result['finance'] = {'billed': str(billed), 'paid': str(paid), 'balance': str(billed-paid), 'recent': recent}
    response = Response(result)
    response['Cache-Control'] = 'private, no-store'
    return response
