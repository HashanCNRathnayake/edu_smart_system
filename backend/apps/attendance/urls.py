from django.urls import path
from . import views

urlpatterns = [
    path("attendance/lookup/", views.lookup),
    path('attendance/classes/', views.classes),
    path('attendance/classes/<int:pk>/', views.roster),
    path('attendance/summary/', views.summary),
]
