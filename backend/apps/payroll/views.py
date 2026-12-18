from decimal import Decimal, ROUND_HALF_UP
from django.db import transaction
from django.db.models import Sum
from django.utils import timezone
from rest_framework import serializers
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.exceptions import PermissionDenied, NotFound, ValidationError
from rest_framework.response import Response
from apps.teachers.models import Teacher
from .models import SalaryRate, Payroll, SalaryAdvance


def require(request, permission):
    if not request.user.has_perm('payroll.' + permission):
        raise PermissionDenied()


def teacher_data(t):
    return {'id':t.pk,'name':f'{t.first_name} {t.last_name}', 'number':t.teacher_number,'status':t.status}


def row(p):
    return {'id':p.pk,'number':f'PAY-{p.pk:05d}','teacher':teacher_data(p.teacher),'month':str(p.month),'method':p.method,'rate':str(p.rate),'units':str(p.units),'allowance':str(p.allowance),'institute_method':p.institute_method,'institute_rate':str(p.institute_rate),'student_count':p.student_count,'institute_amount':str(p.institute_amount),'advance_amount':str(p.advance_amount),'advance_reference':p.advance_reference,'other_amount':str(p.other_amount),'other_reason':p.other_reason,'deduction':str(p.deduction),'net':str(p.net),'status':p.status,'reference':p.reference}


class RateInput(serializers.Serializer):
    method = serializers.ChoiceField(choices=['monthly','hourly','class'])
    rate = serializers.DecimalField(max_digits=12, decimal_places=2, min_value=Decimal('0.01'))


class PayrollInput(serializers.Serializer):
    month = serializers.DateField()
    units = serializers.DecimalField(max_digits=8, decimal_places=2, min_value=Decimal('0.01'))
    allowance = serializers.DecimalField(max_digits=12, decimal_places=2, min_value=Decimal('0'))
    institute_method = serializers.ChoiceField(choices=['none','fixed','percent','student'])
    institute_rate = serializers.DecimalField(max_digits=12, decimal_places=2, min_value=Decimal('0'))
    student_count = serializers.IntegerField(min_value=0, max_value=1000000)
    advance_amount = serializers.DecimalField(max_digits=12, decimal_places=2, min_value=Decimal('0'))
    advance_reference = serializers.CharField(max_length=120, allow_blank=True)
    advance_id = serializers.IntegerField(min_value=1, required=False, allow_null=True)
    other_amount = serializers.DecimalField(max_digits=12, decimal_places=2, min_value=Decimal('0'))
    other_reason = serializers.CharField(max_length=250, allow_blank=True)

    def validate(self, v):
        method, rate, count = v['institute_method'], v['institute_rate'], v['student_count']
        if method == 'none' and rate != 0:
            raise serializers.ValidationError('No institute portion requires a zero rate.')
        if method == 'percent' and rate > 100:
            raise serializers.ValidationError('Institute percentage cannot exceed 100.')
        if method != 'none' and rate <= 0:
            raise serializers.ValidationError('Institute rate must be positive.')
        if (method == 'student' and count == 0) or (method != 'student' and count != 0):
            raise serializers.ValidationError('Enter a positive student count only for per-student deductions.')
        if v['advance_amount'] and not v.get('advance_id'):
            raise serializers.ValidationError('Select a recorded salary advance.')
        if v['other_amount'] and not v['other_reason']:
            raise serializers.ValidationError('Enter a reason for other deductions.')
        return v


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def directory(request):
    require(request,'view_payroll'); require(request,'view_salaryrate')
    rates = {r.teacher_id:r for r in SalaryRate.objects.all()}
    return Response({'teachers':[dict(teacher_data(t),rate=str(rates[t.pk].rate) if t.pk in rates else None,method=rates[t.pk].method if t.pk in rates else None) for t in Teacher.objects.order_by('pk')], 'advances':[advance_row(a) for a in SalaryAdvance.objects.select_related('teacher').order_by('-pk')], 'records':[row(p) for p in Payroll.objects.select_related('teacher').order_by('-month','-pk')]})


@api_view(['POST'])
@permission_classes([IsAuthenticated])
@transaction.atomic
def rate(request, pk):
    require(request,'change_salaryrate'); require(request,'add_salaryrate')
    data=RateInput(data=request.data); data.is_valid(raise_exception=True)
    t=Teacher.objects.select_for_update().filter(pk=pk,status='active').first()
    if not t: raise NotFound('Active teacher not found.')
    SalaryRate.objects.update_or_create(teacher=t,defaults=data.validated_data)
    return Response({'detail':'Salary rate saved.'})


@api_view(['POST'])
@permission_classes([IsAuthenticated])
@transaction.atomic
def generate(request, pk):
    require(request,'add_payroll')
    data=PayrollInput(data=request.data); data.is_valid(raise_exception=True)
    v=data.validated_data
    t=Teacher.objects.select_for_update().filter(pk=pk,status='active').first()
    if not t: raise NotFound('Active teacher not found.')
    r=SalaryRate.objects.filter(teacher=t).first()
    if not r: raise ValidationError('Configure a salary rate first.')
    if v['month'].day != 1 or v['month'] > timezone.localdate().replace(day=1): raise ValidationError('Choose a current or past payroll month.')
    if Payroll.objects.filter(teacher=t,month=v['month']).exists(): raise ValidationError('Payroll already exists for this teacher and month.')
    # The teacher lock serializes advance issuance and payroll reservations.
    advance_id = v.pop('advance_id', None)
    if v['advance_amount']:
        advance = SalaryAdvance.objects.filter(pk=advance_id, teacher=t).first()
        if not advance:
            raise ValidationError('Choose an advance belonging to this teacher.')
        reserved = Payroll.objects.filter(advance=advance).aggregate(total=Sum('advance_amount'))['total'] or Decimal('0')
        if v['advance_amount'] > advance.amount - reserved:
            raise ValidationError('Recovery exceeds the available advance balance.')
        v.update(advance=advance, advance_reference=advance.reference)
    elif advance_id:
        raise ValidationError('Enter a positive recovery amount or clear the advance selection.')
    else:
        v['advance_reference'] = ''
    units=v['units']
    if r.method=='monthly' and units!=1: raise ValidationError('Monthly salary requires one unit.')
    if r.method=='class' and units!=units.to_integral_value(): raise ValidationError('Class count must be a whole number.')
    # Round each monetary component before calculating the final payable amount.
    basic = (r.rate * units).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
    method, rate = v['institute_method'], v['institute_rate']
    portion = {'none': Decimal('0'), 'fixed': rate,
               'percent': basic * rate / 100,
               'student': rate * v['student_count']}[method]
    portion = portion.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
    deduction = portion + v['advance_amount'] + v['other_amount']
    if deduction >= Decimal('10000000000'):
        raise ValidationError('Total deductions exceed the allowed range.')
    v.update(institute_amount=portion, deduction=deduction)
    net = basic + v['allowance'] - deduction
    if net<0 or net>=Decimal('100000000000000'): raise ValidationError('Net salary is outside the allowed range.')
    p=Payroll.objects.create(teacher=t,method=r.method,rate=r.rate,net=net,created_by=request.user,**v)
    return Response(row(p),status=201)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
@transaction.atomic
def transition(request, pk):
    require(request,'change_payroll')
    p=Payroll.objects.select_for_update().filter(pk=pk).first()
    if not p: raise NotFound()
    action=request.data.get('action')
    if action=='approve' and p.status=='pending':
        p.status='approved'; p.approved_by=request.user; p.approved_at=timezone.now()
    elif action=='pay' and p.status=='approved':
        ref=serializers.CharField(max_length=120,allow_blank=False); p.reference=ref.run_validation(request.data.get('reference',''))
        p.status='paid'; p.paid_by=request.user; p.paid_at=timezone.now()
    else: raise ValidationError('Invalid payroll status transition.')
    p.save()
    return Response(row(p))


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def summary(request):
    require(request,'view_payroll')
    today=timezone.localdate()
    paid=Payroll.objects.filter(status='paid',paid_at__date__gte=today.replace(day=1),paid_at__date__lte=today).aggregate(total=Sum('net'))['total'] or Decimal('0')
    outstanding=Payroll.objects.filter(status='approved').aggregate(total=Sum('net'))['total'] or Decimal('0')
    return Response({'paid':str(paid),'outstanding':str(outstanding)})



def advance_row(a):
    records = Payroll.objects.filter(advance=a)
    reserved = records.exclude(status='paid').aggregate(total=Sum('advance_amount'))['total'] or Decimal('0')
    recovered = records.filter(status='paid').aggregate(total=Sum('advance_amount'))['total'] or Decimal('0')
    return {'id': a.pk, 'teacher_id': a.teacher_id, 'teacher': teacher_data(a.teacher),
            'amount': str(a.amount), 'reference': a.reference, 'issued_on': str(a.issued_on),
            'reserved': str(reserved), 'recovered': str(recovered),
            'outstanding': str(a.amount-recovered), 'available': str(a.amount-recovered-reserved)}


class AdvanceInput(serializers.Serializer):
    amount = serializers.DecimalField(max_digits=12, decimal_places=2, min_value=Decimal('0.01'))
    reference = serializers.CharField(max_length=120)
    issued_on = serializers.DateField()


@api_view(['POST'])
@permission_classes([IsAuthenticated])
@transaction.atomic
def issue_advance(request, pk):
    require(request, 'add_payroll'); require(request, 'change_payroll')
    data = AdvanceInput(data=request.data); data.is_valid(raise_exception=True)
    t = Teacher.objects.select_for_update().filter(pk=pk, status='active').first()
    if not t: raise NotFound('Active teacher not found.')
    v = data.validated_data
    if v['issued_on'] > timezone.localdate(): raise ValidationError('Issue date cannot be in the future.')
    # The unique reference is also enforced at database level for concurrent requests.
    from django.db import IntegrityError
    try:
        with transaction.atomic():
            a = SalaryAdvance.objects.create(teacher=t, recorded_by=request.user, **v)
    except IntegrityError:
        raise ValidationError('Advance reference already exists.')
    return Response(advance_row(a), status=201)
