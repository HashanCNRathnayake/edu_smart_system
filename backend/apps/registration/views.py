import base64
import io
import re
from PIL import Image, ImageOps
import pytesseract
from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Q
from django.utils import timezone
from django.views.decorators.csrf import csrf_protect
from rest_framework.decorators import api_view, permission_classes, throttle_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.throttling import AnonRateThrottle, UserRateThrottle
from rest_framework.response import Response
from apps.students.models import Student, StudentNumberCounter
from apps.students.serializers import StudentSerializer
from .models import Application

class PublicAnonThrottle(AnonRateThrottle):
    rate = '10/hour'
    scope = 'registration_anon'
class PublicUserThrottle(UserRateThrottle):
    rate = '20/hour'
    scope = 'registration_user'

FIELDS = ('first_name','last_name','date_of_birth','email','phone','address','guardian_name','guardian_phone')

def clean(data):
    serializer = StudentSerializer(data={k:data[k] for k in (*FIELDS,'photo_data') if k in data})
    serializer.is_valid(raise_exception=True)
    return serializer.validated_data

def duplicates(data):
    query = Q(first_name__iexact=data['first_name'], last_name__iexact=data['last_name'])
    if data.get('email'): query |= Q(email__iexact=data['email'])
    if data.get('phone'): query |= Q(phone=data['phone'])
    return Student.objects.filter(query).exists()

@api_view(['POST'])
@permission_classes([AllowAny])
@throttle_classes([PublicAnonThrottle, PublicUserThrottle])
@csrf_protect
def ocr(request):
    upload = request.FILES.get('document')
    if not upload or upload.size > 5*1024*1024:
        return Response({'detail':'Upload an image under 5 MB.'}, status=400)
    try:
        with Image.open(upload) as image:
            if image.format not in ('JPEG','PNG','WEBP') or image.width*image.height > 16000000: raise ValueError()
            image = ImageOps.exif_transpose(image).convert('L')
            image.thumbnail((2200,2200))
            pytesseract.pytesseract.tesseract_cmd = getattr(settings,'TESSERACT_CMD','tesseract')
            text = pytesseract.image_to_string(image, lang='eng', timeout=15)[:12000]
    except (OSError, ValueError, Image.DecompressionBombError):
        return Response({'detail':'Invalid image or OCR engine unavailable.'}, status=400)
    except (RuntimeError, pytesseract.TesseractError):
        return Response({'detail':'OCR unavailable or timed out. Enter details manually.'}, status=503)
    suggestions = {}
    for field,label in [('first_name','first name'),('last_name','last name'),('email','email'),('phone','phone')]:
        match = re.search(r'^'+label+r'\s*:\s*([^\r\n]+)',text,re.I|re.M)
        if match: suggestions[field]=match.group(1).strip()[:100]
    return Response({'text':text,'suggestions':suggestions})

@api_view(['POST'])
@permission_classes([AllowAny])
@throttle_classes([PublicAnonThrottle, PublicUserThrottle])
@csrf_protect
def submit(request):
    data = clean(request.data)
    photo = data.pop('photo_data',None)
    if data.get('date_of_birth'): data['date_of_birth']=data['date_of_birth'].isoformat()
    app = Application.objects.create(data=data,photo=photo)
    return Response({'reference':str(app.pk)},status=201)

@api_view(['GET','POST'])
@permission_classes([IsAuthenticated])
@transaction.atomic
def review(request):
    if not request.user.has_perms(['students.view_student','students.add_student']):
        return Response({'detail':'Permission denied.'},status=403)
    if request.method=='GET':
        return Response([{'id':str(a.pk),'data':a.data,'status':a.status,'reason':a.reason,'duplicate':duplicates(a.data),'portrait':'data:image/jpeg;base64,'+base64.b64encode(a.photo).decode() if a.photo else None} for a in Application.objects.order_by('-created_at')[:100]])
    try: app=Application.objects.select_for_update().get(pk=request.data.get('id'))
    except (Application.DoesNotExist, ValueError, ValidationError): return Response({'detail':'Application not found.'},status=404)
    if app.status!='pending': return Response({'detail':'Already reviewed.'},status=409)
    action=request.data.get('action')
    if action=='approve':
        # Serialize approvals with the existing student number allocator.
        if not StudentNumberCounter.objects.select_for_update().filter(pk=1).exists(): return Response({'detail':'Initialize student numbering first.'},status=409)
        data=clean(app.data)
        if duplicates(data) and request.data.get('confirm_duplicate') is not True: return Response({'detail':'Possible duplicate. Verify identity and explicitly confirm.'},status=409)
        serializer=StudentSerializer(data=app.data); serializer.is_valid(raise_exception=True)
        app.student=serializer.save(created_by=request.user,photo=app.photo)
        app.status='approved'
    elif action=='reject':
        reason=str(request.data.get('reason','')).strip()[:1000]
        if not reason: return Response({'detail':'Rejection reason required.'},status=400)
        app.reason=reason; app.status='rejected'
    else: return Response({'detail':'Invalid action.'},status=400)
    app.reviewed_by=request.user; app.reviewed_at=timezone.now(); app.save()
    return Response({'status':app.status,'student_number':app.student.student_number if app.student else None})
