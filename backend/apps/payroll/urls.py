from django.urls import path
from . import views
urlpatterns = [path("payroll/advance/<int:pk>/",views.issue_advance),path('payroll/',views.directory),path('payroll/rate/<int:pk>/',views.rate),path('payroll/generate/<int:pk>/',views.generate),path('payroll/transition/<int:pk>/',views.transition),path('payroll/summary/',views.summary)]
