from django.urls import path
from . import views
urlpatterns = [path('payments/lookup/', views.lookup), path('payments/issue/<int:pk>/', views.issue), path('payments/record/<int:pk>/', views.record), path('payments/summary/', views.summary)]
