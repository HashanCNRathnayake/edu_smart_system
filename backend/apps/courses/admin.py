from django.contrib import admin
from .models import Course, Batch, Enrolment

admin.site.register([Course, Batch, Enrolment])
