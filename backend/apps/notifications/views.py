"""Administrator-only communications. Cloud prompts contain no recipient data."""
import re
from urllib.parse import urlencode
from django.conf import settings
from django.core.mail import send_mail
from django.core.validators import validate_email
from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Q, Count
from django.utils import timezone
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAdminUser
from rest_framework.response import Response
from apps.students.models import Student
from apps.teachers.models import Teacher
from apps.assistant.models import AIConfiguration
from apps.assistant import gemini, local_ai
from .models import Notification

TEMPLATES = {
    'payment_reminder': ('Payment reminder', 'Please review your outstanding course fees and contact the administration if you need assistance.'),
    'payment_confirmation': ('Payment confirmation', 'Your payment has been recorded. Please contact the administration if you need a receipt.'),
    'attendance_warning': ('Attendance reminder', 'Please attend your scheduled classes regularly and contact the administration regarding any absences.'),
    'registration_confirmation': ('Registration confirmation', 'Thank you for your registration. Please contact the administration for further information.'),
    'class_reminder': ('Class reminder', 'Please check your current class schedule and attend your upcoming class.'),
    'class_cancellation': ('Class cancellation', 'A class schedule has changed. Please contact the administration for the updated arrangements.'),
    'salary_confirmation': ('Salary payment confirmation', 'Please contact the administration for confirmation of your salary payment details.'),
    'announcement': ('Institutional announcement', 'Please review the following announcement from the administration.'),
}

def deny(request):
    return None if request.user.is_superuser else Response({'detail':'Administrator only.'}, status=403)

def recipient_row(obj, kind):
    return {'id':str(obj.pk),'type':kind,'name':f'{obj.first_name} {obj.last_name}','number':obj.student_number if kind=='student' else obj.teacher_number,'email':obj.email,'phone':obj.phone}

def row(obj):
    return {k:getattr(obj,k) for k in ('id','kind','recipient_type','recipient_name','destination','channel','subject','body','status','created_at','approved_at','attempted_at','sent_at')}

@api_view(['GET'])
@permission_classes([IsAdminUser])
def recipients(request):
    if (error:=deny(request)) is not None: return error
    kind=request.query_params.get('type','student')
    if kind not in ('student','teacher'): return Response({'detail':'Invalid recipient type.'},status=400)
    query=request.query_params.get('q','').strip()[:100]
    records=(Student if kind=='student' else Teacher).objects.filter(status='active')
    if query: records=records.filter(Q(first_name__icontains=query)|Q(last_name__icontains=query)|Q(email__icontains=query))
    return Response([recipient_row(obj,kind) for obj in records.order_by('first_name','last_name','pk')[:100]])

@api_view(['POST'])
@permission_classes([IsAdminUser])
def draft_text(request):
    if (error:=deny(request)) is not None: return error
    kind=request.data.get('kind')
    if not isinstance(kind,str) or kind not in TEMPLATES: return Response({'detail':'Invalid template.'},status=400)
    subject,body=TEMPLATES[kind]
    mode='template'
    if request.data.get('ai') is True:
        config=AIConfiguration.objects.filter(pk=1).first()
        # Only fixed generic text goes to the provider, never a name, balance or free-form input.
        prompt='Rewrite this generic educational institution notification professionally in under 80 words. Return only the message body. Do not add facts, names, dates, amounts or links: '+body
        try:
            if config and config.provider=='gemini': answer=gemini.generate(config.gemini_model,prompt); mode='gemini'
            elif config and config.provider=='ollama': answer=local_ai.generate(prompt); mode='ollama'
            else: answer=''
            if answer and len(answer)<=2000: body=answer
            else: mode='template'
        except (local_ai.AIUnavailable,ValueError): mode='template'
    return Response({'subject':subject,'body':body,'mode':mode})

@api_view(['GET','POST'])
@permission_classes([IsAdminUser])
def directory(request):
    if (error:=deny(request)) is not None: return error
    if request.method=='GET':
        records=Notification.objects.all()
        return Response({'counts':{r['status']:r['total'] for r in records.values('status').annotate(total=Count('id'))},'items':[row(n) for n in records.order_by('-created_at','-pk')[:100]]})
    data=request.data
    kind,typ,channel=data.get('kind'),data.get('recipient_type'),data.get('channel')
    subject,body=data.get('subject'),data.get('body')
    if not isinstance(kind,str) or kind not in TEMPLATES or typ not in ('student','teacher') or channel not in ('email','whatsapp') or not isinstance(subject,str) or not 0<len(subject.strip())<=160 or '\n' in subject or '\r' in subject or not isinstance(body,str) or not 0<len(body.strip())<=4000:
        return Response({'detail':'Invalid notification fields.'},status=400)
    try: obj=(Student if typ=='student' else Teacher).objects.get(pk=data.get('recipient_id'),status='active')
    except (Student.DoesNotExist,Teacher.DoesNotExist,ValueError,TypeError,ValidationError): return Response({'detail':'Active recipient not found.'},status=400)
    dest=obj.email if channel=='email' else re.sub(r'[\s()-]','',obj.phone or '')
    if channel=='email':
        try: validate_email(dest)
        except ValidationError: return Response({'detail':'Recipient has no valid email.'},status=400)
    else:
        if dest.startswith('0'): dest='94'+dest[1:]
        dest=dest.lstrip('+')
        if not re.fullmatch(r'[1-9][0-9]{7,14}',dest): return Response({'detail':'Recipient has no valid phone number.'},status=400)
    name=f'{obj.first_name} {obj.last_name}'
    notification=Notification.objects.create(kind=kind,recipient_type=typ,recipient_id=str(obj.pk),recipient_name=name,destination=dest,channel=channel,subject=subject.strip(),body=f'Dear {name},\n\n{body.strip()}\n\nAdministration',created_by=request.user)
    return Response(row(notification),status=201)

@api_view(['POST'])
@permission_classes([IsAdminUser])
def transition(request,pk):
    if (error:=deny(request)) is not None: return error
    action=request.data.get('action')
    with transaction.atomic():
        obj=Notification.objects.select_for_update().filter(pk=pk).first()
        if not obj: return Response({'detail':'Notification not found.'},status=404)
        if action=='approve' and obj.status=='draft':
            obj.status='approved';obj.approved_by=request.user;obj.approved_at=timezone.now();obj.save();return Response(row(obj))
        if action=='cancel' and obj.status in ('draft','approved'):
            obj.status='cancelled';obj.save();return Response(row(obj))
        if action!='deliver' or obj.status!='approved': return Response({'detail':'Action not allowed for this status.'},status=409)
        obj.attempted_at=timezone.now()
        if obj.channel=='whatsapp':
            obj.status='prepared';obj.save()
            return Response({**row(obj),'url':'https://wa.me/'+obj.destination+'?'+urlencode({'text':obj.subject+'\n\n'+obj.body})})
        # Commit the sending state before the external side effect; duplicate clicks cannot resend.
        obj.status='sending';obj.save()
    try:
        sent=send_mail(obj.subject,obj.body,settings.DEFAULT_FROM_EMAIL,[obj.destination],fail_silently=False)
        if sent!=1: raise RuntimeError('Mail backend did not accept message')
    except Exception:
        Notification.objects.filter(pk=pk,status='sending').update(status='failed')
        return Response({'detail':'Email delivery failed or is uncertain. Check SMTP and delivery before creating another draft.'},status=502)
    Notification.objects.filter(pk=pk,status='sending').update(status='sent',sent_at=timezone.now())
    obj.refresh_from_db();return Response(row(obj))
