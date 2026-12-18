from django.urls import path
from . import views
urlpatterns = [path('registration/ocr/',views.ocr),path('registration/submit/',views.submit),path('registration/review/',views.review)]
