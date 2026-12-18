"""Read-only dashboard summaries and bounded, permission-filtered search."""
from datetime import timedelta
from django.db.models import Q, Sum, Count
from django.db.models.functions import TruncMonth
from django.utils import timezone
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from apps.students.models import Student
from apps.teachers.models import Teacher
from apps.courses.models import Course, Batch
from apps.payments.models import Payment
from apps.attendance.models import Attendance
from apps.attendance.views import classes_for


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def overview(request):
    user = request.user
    today = timezone.localdate()
    month = today.replace(day=1)
    months = [month]
    for _ in range(5):
        months.insert(0, (months[0] - timedelta(days=1)).replace(day=1))
    result = {'revenue': None, 'attendance': None, 'activity': []}
    events = []
    def recent(rows, field, label, page):
        for stamp in rows.order_by('-'+field).values_list(field, flat=True)[:8]:
            events.append({'time': stamp.isoformat(), 'label': label, 'page': page})
    if user.has_perm('payments.view_payment'):
        payments = Payment.objects.filter(recorded_at__date__lte=today)
        totals = {r['month'].date(): r['total'] for r in payments.filter(recorded_at__date__gte=months[0]).annotate(month=TruncMonth('recorded_at')).values('month').annotate(total=Sum('amount'))}
        result['revenue'] = [{'month': m.strftime('%b %Y'), 'amount': str(totals.get(m, 0))} for m in months]
        recent(payments, 'recorded_at', 'Student payment recorded', 'Payments')
    if user.has_perm('attendance.view_attendance'):
        rows = Attendance.objects.filter(scheduled_class__in=classes_for(user).filter(status='scheduled', date__range=(today-timedelta(days=6), today)))
        totals = {(r['scheduled_class__date'],r['status']):r['total'] for r in rows.values('scheduled_class__date','status').annotate(total=Count('pk'))}
        result['attendance'] = [{'date': (day:=today-timedelta(days=i)).isoformat(), **{s:totals.get((day,s),0) for s in ['present','late','absent','excused']}} for i in range(6,-1,-1)]
        recent(rows, 'updated_at', 'Attendance record updated', 'Attendance')
    if user.has_perm('students.view_student'):
        recent(Student.objects.all(), 'created_at', 'Student registered', 'Students')
    if user.has_perm('teachers.view_teacher'):
        recent(Teacher.objects.all(), 'created_at', 'Teacher registered', 'Teachers')
    result['activity'] = sorted(events, key=lambda e:e['time'], reverse=True)[:8]
    return Response(result)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def search(request):
    q = request.query_params.get('q','').strip()
    if not 2 <= len(q) <= 100:
        return Response({'results': []})
    user = request.user
    results = []
    names = Q(first_name__icontains=q)|Q(last_name__icontains=q)
    parts = q.split()
    if len(parts)>1:
        names |= Q(first_name__icontains=' '.join(parts[:-1]),last_name__icontains=parts[-1])
    if user.has_perm('students.view_student'):
        for r in Student.objects.filter(names|Q(student_number__icontains=q)).order_by('student_number')[:8]:
            results.append({'page':'Students','title':f'{r.first_name} {r.last_name}','detail':r.student_number})
    if user.has_perm('teachers.view_teacher'):
        match = names
        if q.upper().startswith('TCH-') and q[4:].isdigit() and len(q[4:])<=10:
            match |= Q(pk=int(q[4:]))
        for r in Teacher.objects.filter(match).order_by('pk')[:8]:
            results.append({'page':'Teachers','title':f'{r.first_name} {r.last_name}','detail':r.teacher_number})
    if user.has_perm('courses.view_course'):
        for r in Course.objects.filter(Q(code__icontains=q)|Q(name__icontains=q)).order_by('code')[:8]:
            results.append({'page':'Courses','title':r.name,'detail':r.code})
    if user.has_perm('courses.view_batch'):
        for r in Batch.objects.filter(code__icontains=q).order_by('code')[:8]:
            results.append({'page':'Courses','title':r.code,'detail':'Batch'})
    return Response({'results':results})
