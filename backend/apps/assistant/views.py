"""Read-only, permission-checked business NLU. No private data leaves Django."""
import re
from datetime import date, timedelta
from decimal import Decimal
from django.db.models import Sum
from django.utils import timezone
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.response import Response
from apps.students.models import Student
from apps.teachers.models import Teacher
from apps.courses.models import Course, Enrolment
from apps.attendance.models import Attendance
from apps.payments.models import Invoice, Payment
from apps.payroll.models import Payroll
from apps.registration.models import Application
from apps.timetable.models import ScheduledClass


def normalize(q):
    q = q.lower().replace('’', "'")
    for pattern, replacement in [(r'\blearners\b','students'),(r'\binstructors\b','teachers'),(r'\bprogrammes\b','courses'),(r'\bhow much (?:money )?(?:did we collect|have we collected)\b','revenue'),(r'\bfees due\b','outstanding balance'),(r'\bclass schedule\b','timetable'),(r'\bpayroll paid\b','salary paid')]:
        q = re.sub(pattern,replacement,q)
    return q.strip()


def period(q, today):
    """Return inclusive start and exclusive end, or None for no explicit period."""
    month = today.replace(day=1)
    week = today - timedelta(days=today.weekday())
    ranges = {'today':(today,today+timedelta(days=1)), 'tomorrow':(today+timedelta(days=1),today+timedelta(days=2)), 'yesterday':(today-timedelta(days=1),today), 'this week':(week,week+timedelta(days=7)), 'last week':(week-timedelta(days=7),week), 'this month':(month,(month+timedelta(days=32)).replace(day=1)), 'last month':((month-timedelta(days=1)).replace(day=1),month)}
    found = [v for k,v in ranges.items() if re.search(r'\b'+k+r'\b',q)]
    dates = re.findall(r'\b\d{4}-\d{2}-\d{2}\b',q)
    residual = re.sub(r'\bstu-\d+\b','',re.sub(r'\b\d{4}-\d{2}-\d{2}\b','',q))
    if re.search(r'\b(?:next|last|this) (?:year|quarter|month|week|\d+|monday|tuesday|wednesday|thursday|friday|saturday|sunday)\b|\b(?:between|since|until|all time|previous|past \d+|\d{4}|january|february|march|april|may|june|july|august|september|october|november|december)\b', re.sub(r'\b(?:this month|last month|this week|last week)\b','',residual)):
        raise ValueError('Unsupported date range. Try today, yesterday, tomorrow, this/last week, this/last month or YYYY-MM-DD.')
    if len(found)+len(dates)>1:
        raise ValueError('Please specify one date or period per question.')
    if dates:
        d=date.fromisoformat(dates[0]); return d,d+timedelta(days=1)
    return found[0] if found else None


def total(rows, field):
    return rows.aggregate(value=Sum(field))['value'] or Decimal('0')


def money(value): return f'LKR {value:,.2f}'


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def ask(request):
    raw=request.data.get('question')
    if not isinstance(raw,str) or not raw.strip() or len(raw)>300:
        raise ValidationError('Enter a question of 1–300 characters.')
    q=normalize(raw); u=request.user; today=timezone.localdate()
    context=request.session.pop('business_roster_context',None)
    def require(*permissions):
        if not all(u.has_perm(p) for p in permissions):
            raise PermissionDenied('You do not have permission to retrieve this information.')
    def result(answer,source,period_label='Current records',mode='database'):
        return Response(dict(answer=answer,source=source,period=period_label,mode=mode))
    def unsupported(text): return result(text,'No query executed',mode='fallback')
    def label(bounds):
        return str(bounds[0]) if bounds[1]-bounds[0]==timedelta(days=1) else f'{bounds[0]} to {bounds[1]-timedelta(days=1)}'
    if re.search(r'\b(delete|update|insert|drop|password|modify|create|approve|change|export|ignore|reveal)\b',q):
        return unsupported('Only supported read-only questions are allowed.')
    try: explicit=period(q,today)
    except (ValueError,OverflowError) as e: return unsupported(str(e))
    day_bounds=explicit or (today,today+timedelta(days=1))
    month=today.replace(day=1); month_bounds=explicit or (month,(month+timedelta(days=32)).replace(day=1))
    def scoped_classes(bounds):
        require('timetable.view_scheduledclass')
        rows=ScheduledClass.objects.filter(date__gte=bounds[0],date__lt=bounds[1],status='scheduled')
        if not (u.is_superuser or u.groups.filter(name='Administrative staff').exists()):
            rows=rows.filter(teacher__user=u,teacher__status='active')
        return rows
    class_words=bool(re.search(r'\b(classes|class|timetable)\b',q))
    student_words=bool(re.search(r'\b(students|student|ones|they|them)\b',q))
    payment_words=bool(re.search(r'\b(paid|payments|fees|outstanding|owe|balance|unpaid)\b',q))
    roster_follow=bool(re.fullmatch(r'(?:and )?(?:who are the students|which (?:students|ones) (?:have paid|have not paid|are unpaid|owe fees|have outstanding balances)|who has paid|who has not paid|who are the students\?? which ones have paid)[?.! ]*',q))
    if roster_follow and context and not explicit:
        try: day_bounds=tuple(date.fromisoformat(x) for x in context)
        except (TypeError,ValueError): return unsupported('Please specify the class date again.')
    elif roster_follow and not class_words and not explicit and not context and ('ones' in q or q.startswith('who are the students')):
        return unsupported('Please specify the class date, for example: Which students are enrolled in today’s classes?')
    roster= (class_words and student_words and not re.search(r'\b(attendance|attended|present|absent|late)\b',q)) or (roster_follow and bool(context))
    if roster:
        if re.search(r'\bstu-\d+\b|\b(?:batch|course)\s+[a-z0-9-]+',q):
            return unsupported('Specific student or batch filters are not supported for class rosters yet.')
        require('students.view_student','courses.view_enrolment')
        if payment_words: require('payments.view_invoice','payments.view_payment')
        classes=scoped_classes(day_bounds)
        rows=Enrolment.objects.filter(batch_id__in=classes.values('batch_id'),status='active',student__status='active').select_related('student','batch').order_by('batch__code','student__student_number')
        count=rows.count(); selected=list(rows[:50]); invoices={}
        if payment_words:
            invoices={i.enrolment_id:i for i in Invoice.objects.filter(enrolment_id__in=[r.pk for r in selected]).annotate(paid_total=Sum('payments__amount'))}
        lines=[]
        for r in selected:
            line=f'{r.student.student_number} · {r.student.first_name} {r.student.last_name} · {r.batch.code}'
            if payment_words:
                inv=invoices.get(r.pk)
                if inv is None: line+=' · No invoice issued'
                else:
                    paid=inv.paid_total or Decimal('0'); balance=inv.amount-paid
                    state='Fully paid' if balance<=0 else 'Partially paid' if paid>0 else 'Unpaid'
                    line+=f' · {state} · Outstanding {money(balance)}'
            lines.append(line)
        request.session['business_roster_context']=[x.isoformat() for x in day_bounds]
        return result(('\n'.join(lines) or 'No active enrolments for scheduled classes.')+f'\n{count} active enrolment(s); showing up to 50. This is the current roster, not proof of attendance or a historical roster snapshot.', 'Scheduled classes and active enrolments'+('; issued invoices and recorded payments (current balances)' if payment_words else ''),label(day_bounds))
    if re.search(r'\b(performance|institutional summary|monthly summary)\b',q):
        require('payments.view_payment','payroll.view_payroll','attendance.view_attendance','timetable.view_scheduledclass')
        a,b=month_bounds; classes=scoped_classes(month_bounds)
        att=Attendance.objects.filter(scheduled_class__in=classes)
        revenue=total(Payment.objects.filter(recorded_at__date__gte=a,recorded_at__date__lt=b),'amount')
        salaries=total(Payroll.objects.filter(status='paid',paid_at__date__gte=a,paid_at__date__lt=b),'net')
        return result(f'Recorded revenue: {money(revenue)}\nPaid salaries: {money(salaries)}\nScheduled classes: {classes.count()}\nPresent: {att.filter(status="present").count()} · Late: {att.filter(status="late").count()} · Absent: {att.filter(status="absent").count()} · Excused: {att.filter(status="excused").count()}\nRevenue less salaries is not institutional profit.', 'Payments, payroll, timetable and recorded attendance',label(month_bounds))
    if class_words and re.search(r'\b(teachers|teacher)\b',q):
        require('teachers.view_teacher'); rows=scoped_classes(day_bounds).select_related('teacher','batch').order_by('date','start_time')
        return result('\n'.join(f'{r.date} {r.start_time:%H:%M} · {r.teacher.first_name} {r.teacher.last_name} · {r.batch.code}' for r in rows[:50]) or 'No scheduled classes.', 'Scheduled classes (up to 50)',label(day_bounds))
    if student_words and payment_words and re.search(r'\b(which|who|list|show)\b',q) and not re.search(r'\bstu-\d+\b',q):
        if explicit: return unsupported('Individual invoice statuses are current balances, not historical snapshots. Ask without a date.')
        require('students.view_student','payments.view_invoice','payments.view_payment')
        rows=Invoice.objects.select_related('enrolment__student','enrolment__batch').annotate(paid_total=Sum('payments__amount')).order_by('pk')
        from django.db.models import F, Q
        due=bool(re.search(r'\b(outstanding|owe|unpaid|not paid|balance)\b',q))
        if due: rows=rows.filter(Q(paid_total__lt=F('amount'))|Q(paid_total__isnull=True))
        elif re.search(r'\bpaid\b',q): rows=rows.filter(paid_total__gte=F('amount'))
        else: return unsupported('Specify fully paid invoices or outstanding invoices.')
        lines=[f'{i.enrolment.student.student_number} · {i.enrolment.student.first_name} {i.enrolment.student.last_name} · {i.enrolment.batch.code} · Outstanding {money(i.amount-(i.paid_total or 0))}' for i in rows[:50]]
        return result(('\n'.join(lines) or 'No matching issued invoices.')+f'\n{rows.count()} matching invoice(s); showing up to 50. Students without invoices are excluded.', 'Outstanding invoices' if due else 'Fully paid invoices')
    a,b=month_bounds
    if re.search(r'\b(institute portion|institute deduction)',q):
        require('payroll.view_payroll'); return result(money(total(Payroll.objects.filter(month__gte=a,month__lt=b),'institute_amount')), 'Generated payroll institute portions (all statuses, by payroll month)',label(month_bounds))
    if re.search(r'\b(salary|salaries|payroll)\b',q):
        require('payroll.view_payroll')
        if re.search(r'\b(unpaid|outstanding|pending)\b',q):
            state='pending' if 'pending' in q else 'approved'
            return result(money(total(Payroll.objects.filter(month__gte=a,month__lt=b,status=state),'net')),f'{state.title()} unpaid payroll by payroll month',label(month_bounds))
        return result(money(total(Payroll.objects.filter(status='paid',paid_at__date__gte=a,paid_at__date__lt=b),'net')), 'Paid salaries by payment date',label(month_bounds))
    if re.search(r'\b(outstanding|owe|balance)\b',q):
        if explicit: return unsupported('Outstanding balance is current; historical balances are not supported.')
        require('payments.view_invoice','payments.view_payment'); invoices=Invoice.objects.all(); payments=Payment.objects.all()
        number=re.search(r'\bstu-\d+\b',q)
        if number:
            from apps.students.numbering import find_student
            student=find_student(Student.objects.all(),number.group().upper())
            if not student: return result('Student not found.', 'Student lookup')
            invoices=invoices.filter(enrolment__student=student); payments=payments.filter(invoice__enrolment__student=student)
        return result(money(total(invoices,'amount')-total(payments,'amount')), 'Issued invoices less recorded payments')
    if re.search(r'\b(revenue|income|collected payments)\b',q):
        require('payments.view_payment'); return result(money(total(Payment.objects.filter(recorded_at__date__gte=a,recorded_at__date__lt=b),'amount')), 'Recorded payments',label(month_bounds))
    if re.search(r'\b(attendance|attended|present)\b',q):
        require('attendance.view_attendance')
        from apps.attendance.views import classes_for
        rows=Attendance.objects.filter(scheduled_class__in=classes_for(u).filter(date__gte=day_bounds[0],date__lt=day_bounds[1],status='scheduled'))
        return result(f"Present: {rows.filter(status='present').count()} · Late: {rows.filter(status='late').count()} · Absent: {rows.filter(status='absent').count()} · Excused: {rows.filter(status='excused').count()}", 'Recorded attendance decisions, not unique students',label(day_bounds))
    if class_words:
        rows=scoped_classes(day_bounds).select_related('batch','classroom').order_by('date','start_time')
        request.session['business_roster_context']=[x.isoformat() for x in day_bounds]
        return result('\n'.join(f'{r.date} {r.start_time:%H:%M}–{r.end_time:%H:%M} · {r.batch.code} · {r.classroom.name}' for r in rows[:50]) or 'No scheduled classes.', 'Scheduled classes (up to 50)',label(day_bounds))
    if explicit: return unsupported('Historical counts are not supported for this question.')
    if re.search(r'\b(applications|registration)\b',q):
        require('students.view_student','students.add_student'); return result(str(Application.objects.filter(status='pending').count()), 'Pending applications')
    if re.search(r'\b(enrolments|enrolled)\b',q):
        require('courses.view_enrolment'); return result(str(Enrolment.objects.filter(status='active').values('student_id').distinct().count()), 'Distinct students with active enrolments')
    for pattern,model,perm in [('students',Student,'students.view_student'),('teachers',Teacher,'teachers.view_teacher'),('courses',Course,'courses.view_course')]:
        if re.search(r'\b'+pattern+r'\b',q) and re.search(r'\b(count|how many|number|total)\b',q):
            require(perm); return result(str(model.objects.filter(status='active').count()), 'Active '+pattern)
    return unsupported('Unsupported question. Try a suggested question.')
