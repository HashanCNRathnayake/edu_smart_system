from django.urls import path
from . import views
urlpatterns=[path('notifications/',views.directory),path('notifications/recipients/',views.recipients),path('notifications/draft-text/',views.draft_text),path('notifications/<int:pk>/transition/',views.transition)]
