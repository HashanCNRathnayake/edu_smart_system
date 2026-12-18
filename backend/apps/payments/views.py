from decimal import Decimal
from django.db import transaction
from django.db.models import Sum
from django.utils import timezone
from rest_framework import serializers
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.exceptions import PermissionDenied, NotFound, ValidationError
from rest_framework.response import Response
from apps.students.models import Student
from apps.students.numbering import find_student
from apps.attendance.views import identity
from apps.courses.models import Enrolment
from .models import Invoice, Payment


def require(user, action):
    if not user.has_perm('payments.' + action):
        raise PermissionDenied()


def invoice_data(invoice):
    payments = list(invoice.payments.order_by('pk'))
    paid = sum((p.amount for p in payments), Decimal('0'))
    return {'id': invoice.pk, 'number': f'INV-{invoice.pk:05d}', 'amount': str(invoice.amount), 'paid': str(paid), 'balance': str(invoice.amount-paid), 'payments': [{'number': f'REC-{p.pk:05d}', 'amount': str(p.amount), 'method': p.method, 'reference': p.reference, 'date': p.recorded_at.isoformat()} for p in payments]}

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def lookup(request):
    require(request.user, 'view_invoice')
    require(request.user, 'view_payment')
    student = find_student(Student.objects.all(), request.query_params.get('number',''))
    if not student: raise NotFound('Student not found.')
    rows = []
    for e in Enrolment.objects.filter(student=student).select_related('batch__course'):
        invoice = Invoice.objects.filter(enrolment=e).first()
        rows.append({'id':e.pk, 'batch':e.batch.code, 'course':e.batch.course.name, 'fee':str(e.batch.course.fee), 'status':e.status, 'invoice':invoice_data(invoice) if invoice else None})
    return Response({'student':identity(student), 'enrolments':rows})

@api_view(['POST'])
@permission_classes([IsAuthenticated])
@transaction.atomic
def issue(request, pk):
    require(request.user, 'add_invoice')
    e = Enrolment.objects.select_for_update().filter(pk=pk).first()
    if not e: raise NotFound()
    existing = Invoice.objects.filter(enrolment=e).first()
    if existing: return Response(invoice_data(existing))
    if e.status != 'active' or e.student.status != 'active' or e.batch.course.fee <= 0:
        raise ValidationError('An active enrolment and positive course fee are required.')
    invoice = Invoice.objects.create(enrolment=e, amount=e.batch.course.fee, issued_by=request.user)
    return Response(invoice_data(invoice), status=201)

class PaymentInput(serializers.Serializer):
    amount = serializers.DecimalField(max_digits=12, decimal_places=2, min_value=Decimal('0.01'))
    method = serializers.ChoiceField(choices=['cash','bank','other'])
    reference = serializers.CharField(max_length=120, required=False, allow_blank=True)
    request_id = serializers.UUIDField()

@api_view(['POST'])
@permission_classes([IsAuthenticated])
@transaction.atomic
def record(request, pk):
    require(request.user, 'add_payment')
    data = PaymentInput(data=request.data); data.is_valid(raise_exception=True)
    values = data.validated_data
    invoice = Invoice.objects.select_for_update().filter(pk=pk).first()
    if not invoice: raise NotFound()
    existing = Payment.objects.filter(request_id=values['request_id']).first()
    if existing:
        if existing.invoice_id != invoice.pk or existing.amount != values['amount'] or existing.method != values['method'] or existing.reference != values.get('reference',''):
            raise ValidationError('Request identifier already used.')
        return Response(invoice_data(invoice))
    paid = invoice.payments.aggregate(total=Sum('amount'))['total'] or Decimal('0')
    if values['amount'] > invoice.amount-paid: raise ValidationError('Payment exceeds outstanding balance.')
    Payment.objects.create(invoice=invoice, recorded_by=request.user, **values)
    return Response(invoice_data(invoice), status=201)

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def summary(request):
    require(request.user, 'view_invoice'); require(request.user, 'view_payment')
    total = Invoice.objects.aggregate(t=Sum('amount'))['t'] or Decimal('0')
    paid = Payment.objects.aggregate(t=Sum('amount'))['t'] or Decimal('0')
    today = timezone.localdate()
    month = Payment.objects.filter(recorded_at__date__gte=today.replace(day=1), recorded_at__date__lte=today).aggregate(t=Sum('amount'))['t'] or Decimal('0')
    return Response({'outstanding':str(total-paid), 'monthly_revenue':str(month)})
