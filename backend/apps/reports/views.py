"""Read-only exports. Explicit columns and permissions prevent accidental data exposure."""
from io import BytesIO
from decimal import Decimal
from xml.sax.saxutils import escape
from django.http import HttpResponse
from django.db.models import Sum
from django.utils import timezone
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.exceptions import PermissionDenied, ValidationError, NotFound
from rest_framework.response import Response
from apps.students.models import Student
from apps.teachers.models import Teacher
from apps.courses.models import Course, Batch, Enrolment
from apps.timetable.models import ScheduledClass
from apps.attendance.models import Attendance
from apps.attendance.views import classes_for
from apps.payments.models import Invoice, Payment
from apps.payroll.models import Payroll

# Every export uses the permissions of its underlying module.
FIN = ('payments.view_invoice', 'payments.view_payment')
SPECS = {
 'students': ('Student directory', ('students.view_student',)),
 'teachers': ('Teacher directory', ('teachers.view_teacher',)),
 'courses': ('Courses', ('courses.view_course',)),
 'batches': ('Batches', ('courses.view_batch',)),
 'enrolments': ('Enrolments', ('courses.view_enrolment',)),
 'timetable': ('Timetable', ('timetable.view_scheduledclass',)),
 'attendance': ('Recorded attendance', ('attendance.view_attendance',)),
 'invoices': ('Invoices and balances (LKR)', FIN),
 'payments': ('Payment history (LKR)', FIN),
 'payroll': ('Payroll and deductions (LKR)', ('payroll.view_payroll',)),
 'student-id': ('Student ID card', ('students.view_student',)),
 'invoice': ('Invoice (LKR)', FIN),
 'receipt': ('Payment receipt (LKR)', FIN),
 'payslip': ('Teacher payslip (LKR)', ('payroll.view_payroll',)),
}
SINGLE = {'student-id':'STU-', 'invoice':'INV-', 'receipt':'REC-', 'payslip':'PAY-'}
LIMIT = 10000

def name(person):
    return f'{person.first_name} {person.last_name}'

def number(prefix, obj):
    return f'{prefix}-{obj.pk:05d}'

def local(dt):
    return timezone.localtime(dt).strftime('%Y-%m-%d %H:%M') if dt else ''

def invoice_row(i):
    paid = i.paid or Decimal('0')
    return [number('INV',i), i.enrolment.student.student_number, name(i.enrolment.student), i.enrolment.batch.code, i.amount, paid, i.amount-paid, local(i.issued_at)]

INV_HEADERS = ['Invoice','Student no.','Student','Batch','Amount','Paid','Balance','Issued']
PAY_HEADERS = ['Receipt','Invoice','Student no.','Amount','Method','Reference','Recorded']
SAL_HEADERS = ['Payroll','Teacher','Month','Method','Rate','Units','Allowance','Institute method','Institute rate','Students','Institute amount','Advance','Advance reference','Other','Other reason','Total deductions','Net','Status','Payment reference']

def payment_row(p):
    return [number('REC',p),number('INV',p.invoice),p.invoice.enrolment.student.student_number,p.amount,p.method,p.reference,local(p.recorded_at)]

def salary_row(p):
    return [number('PAY',p),name(p.teacher),p.month,p.method,p.rate,p.units,p.allowance,p.institute_method,p.institute_rate,p.student_count,p.institute_amount,p.advance_amount,p.advance_reference,p.other_amount,p.other_reason,p.deduction,p.net,p.status,p.reference]

def rows_for(user, key):
    if key=='students':
        return ['Student no.','Name','Status'], ([s.student_number,name(s),s.status] for s in Student.objects.order_by('student_number')[:LIMIT+1])
    if key=='teachers':
        return ['Teacher no.','Name','Employment','Status'], ([t.teacher_number,name(t),t.employment_type,t.status] for t in Teacher.objects.order_by('pk')[:LIMIT+1])
    if key=='courses':
        return ['Code','Name','Weeks','Fee (LKR)','Status'], Course.objects.order_by('code').values_list('code','name','duration_weeks','fee','status')[:LIMIT+1]
    if key=='batches':
        return ['Batch','Course','Teacher','Start','End','Status'], ([b.code,b.course.name,name(b.teacher),b.start_date,b.end_date,b.status] for b in Batch.objects.select_related('course','teacher').order_by('code')[:LIMIT+1])
    if key=='enrolments':
        return ['Student no.','Batch','Enrolled','Status'], Enrolment.objects.order_by('pk').values_list('student__student_number','batch__code','enrolled_on','status')[:LIMIT+1]
    if key=='timetable':
        return ['Date','Start','End','Batch','Teacher','Room','Status'], ([c.date,c.start_time,c.end_time,c.batch.code,name(c.teacher),c.classroom.name,c.status] for c in ScheduledClass.objects.select_related('batch','teacher','classroom').order_by('date','start_time')[:LIMIT+1])
    if key=='attendance':
        return ['Date','Class ID','Batch','Student no.','Status'], Attendance.objects.filter(scheduled_class__in=classes_for(user)).order_by('scheduled_class__date','pk').values_list('scheduled_class__date','scheduled_class_id','scheduled_class__batch__code','student__student_number','status')[:LIMIT+1]
    if key=='invoices':
        return INV_HEADERS, (invoice_row(i) for i in Invoice.objects.select_related('enrolment__student','enrolment__batch').annotate(paid=Sum('payments__amount')).order_by('pk')[:LIMIT+1])
    if key=='payments':
        return PAY_HEADERS, (payment_row(p) for p in Payment.objects.select_related('invoice__enrolment__student').order_by('pk')[:LIMIT+1])
    if key=='payroll':
        return SAL_HEADERS, (salary_row(p) for p in Payroll.objects.select_related('teacher').order_by('-month','pk')[:LIMIT+1])
    raise NotFound()

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def catalog(request):
    return Response([{'key':k,'title':title,'prefix':SINGLE.get(k),'formats':['pdf'] if k in SINGLE else ['pdf','xlsx']} for k,(title,perms) in SPECS.items() if request.user.has_perms(perms)])

def pdf_table(title, headers, rows, vertical=False):
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, LongTable, TableStyle
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4, landscape
    buffer=BytesIO(); page=A4 if vertical else landscape(A4)
    doc=SimpleDocTemplate(buffer,pagesize=page,leftMargin=28,rightMargin=28,topMargin=28,bottomMargin=36)
    styles=getSampleStyleSheet(); cell=ParagraphStyle('cell',fontSize=8,leading=10,wordWrap='CJK')
    head=ParagraphStyle('head',parent=cell,textColor=colors.white)
    def para(v, style): return Paragraph(escape(str(v if v is not None else '')).replace('\n','<br/>'),style)
    data=[[para(h,head) for h in headers]]+[[para(v,cell) for v in row] for row in rows]
    table=LongTable(data,colWidths=[doc.width/len(headers)]*len(headers),repeatRows=1)
    table.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#16354a')),('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.white,colors.HexColor('#edf3f6')]),('VALIGN',(0,0),(-1,-1),'TOP'),('BOTTOMPADDING',(0,0),(-1,-1),6)]))
    story=[Paragraph(escape(title),styles['Title']),Paragraph('EduSmart | Generated '+local(timezone.now()),styles['Normal']),Spacer(1,12)]
    story.append(table if rows else Paragraph('No records available.',styles['Normal']))
    def footer(canvas, doc):
        canvas.setFont('Helvetica',8); canvas.drawRightString(page[0]-28,18,f'Page {doc.page}')
    doc.build(story,onFirstPage=footer,onLaterPages=footer); return buffer.getvalue()

def xlsx_table(title, headers, rows):
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill
    from openpyxl.utils import get_column_letter
    wb=Workbook(); ws=wb.active; ws.title='Report'; ws.append(headers)
    for row in rows:
        ws.append(list(row))
        # User-entered strings must never become spreadsheet formulas.
        for cell in ws[ws.max_row]:
            if isinstance(cell.value,str): cell.data_type='s'
            elif isinstance(cell.value,Decimal): cell.number_format='#,##0.00'
    for c in ws[1]: c.font=Font(bold=True,color='FFFFFF'); c.fill=PatternFill('solid',fgColor='16354A')
    ws.freeze_panes='A2'; ws.auto_filter.ref=ws.dimensions
    for i,h in enumerate(headers,1): ws.column_dimensions[get_column_letter(i)].width=min(42,max(16,len(h)+4))
    out=BytesIO(); wb.save(out); return out.getvalue()

def id_card(student):
    from reportlab.pdfgen import canvas
    from reportlab.lib.units import mm
    from reportlab.lib.utils import ImageReader
    import qrcode
    out=BytesIO(); c=canvas.Canvas(out,pagesize=(86*mm,54*mm))
    c.setFillColorRGB(.08,.21,.30); c.rect(0,43*mm,86*mm,11*mm,fill=1,stroke=0)
    c.setFillColorRGB(1,1,1); c.setFont('Helvetica-Bold',12); c.drawString(4*mm,47*mm,'EduSmart | Student ID')
    c.setFillColorRGB(0,0,0); c.setFont('Helvetica',9)
    if student.photo: c.drawImage(ImageReader(BytesIO(bytes(student.photo))),4*mm,19*mm,20*mm,20*mm,preserveAspectRatio=True,anchor='c')
    else: c.drawString(4*mm,29*mm,'No photo')
    text=c.beginText(4*mm,14*mm); text.setFont('Helvetica',8)
    # Wrap names rather than silently dropping characters.
    from reportlab.lib.utils import simpleSplit
    for line in simpleSplit(name(student),'Helvetica',8,78*mm)[:3]: text.textLine(line)
    c.drawText(text); c.drawString(28*mm,36*mm,student.student_number)
    c.drawString(28*mm,31*mm,student.status.title())
    qr=BytesIO(); qrcode.make(student.student_number).save(qr,format='PNG'); qr.seek(0)
    c.drawImage(ImageReader(qr),57*mm,17*mm,26*mm,26*mm); c.save(); return out.getvalue()

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def download(request, key):
    if key not in SPECS: raise NotFound()
    title, perms=SPECS[key]
    if not request.user.has_perms(perms): raise PermissionDenied()
    fmt=request.query_params.get('file','pdf')
    if fmt not in ('pdf','xlsx') or (key in SINGLE and fmt!='pdf'): raise ValidationError('Unsupported file format.')
    identifier=request.query_params.get('identifier','').strip()
    if key in SINGLE:
        if key=='student-id':
            s=Student.objects.filter(student_number=identifier).first()
            if not s: raise NotFound('Student not found.')
            content=id_card(s)
        else:
            prefix=SINGLE[key]
            if not identifier.startswith(prefix) or not identifier[len(prefix):].isascii() or not identifier[len(prefix):].isdigit() or len(identifier)>23: raise ValidationError('Enter a valid document number.')
            pk=int(identifier[len(prefix):])
            if pk>9223372036854775807: raise ValidationError('Invalid document number.')
            if key=='invoice':
                obj=Invoice.objects.select_related('enrolment__student','enrolment__batch').annotate(paid=Sum('payments__amount')).filter(pk=pk).first(); headers=INV_HEADERS; fn=invoice_row
            elif key=='receipt':
                obj=Payment.objects.select_related('invoice__enrolment__student').filter(pk=pk).first(); headers=PAY_HEADERS; fn=payment_row
            else:
                obj=Payroll.objects.select_related('teacher').filter(pk=pk,status='paid').first(); headers=SAL_HEADERS; fn=salary_row
            if not obj: raise NotFound('Document not found or not yet paid.')
            content=pdf_table(title,['Field','Value'],list(zip(headers,fn(obj))),True)
    else:
        headers, source=rows_for(request.user,key); rows=list(source)
        if len(rows)>LIMIT: raise ValidationError('Report exceeds 10,000 records; contact administrator.')
        # Wide payroll PDFs use one record per vertical field/value block.
        if fmt=='pdf' and len(headers)>10:
            rows=[[r[0],h,v] for r in rows for h,v in zip(headers[1:],r[1:])]; headers=['Record','Field','Value']
        content=pdf_table(title,headers,rows) if fmt=='pdf' else xlsx_table(title,headers,rows)
    response=HttpResponse(content,content_type='application/pdf' if fmt=='pdf' else 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
    response['Content-Disposition']=f'attachment; filename="edusmart-{key}.{fmt}"'; response['Cache-Control']='private, no-store'; return response
