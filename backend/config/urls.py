"""
URL configuration for config project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.2/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""

from apps.accounts import security
from apps.institution import views as institution
from apps.institution import dashboard, student_overview
from apps.assistant.views import ask
from apps.assistant import rag, internal
from apps.assistant import management_views as ai_management
from apps.accounts.views import current_user, sign_in, sign_out
from django.contrib import admin
from django.urls import include, path


urlpatterns = [
    path("api/v1/student-overview/<uuid:pk>/", student_overview.overview),
    path("api/v1/dashboard/overview/", dashboard.overview),
    path("api/v1/dashboard/search/", dashboard.search),
    path("api/v1/institution/public/", institution.public_profile),
    path("api/v1/institution/settings/", institution.update_profile),
    path("api/v1/", include("apps.notifications.urls")),
    path("api/v1/assistant/documents/ask/", internal.document_ask),
    path("api/v1/ai/documents/<int:pk>/index/", rag.rebuild),
    path("api/v1/ai/public/ask/", rag.public_ask),
    path("api/v1/ai/config/", ai_management.configuration),
    path("api/v1/ai/test/", ai_management.test_provider),
    path("api/v1/ai/documents/", ai_management.documents),
    path("api/v1/ai/documents/<int:pk>/", ai_management.document),
    path("api/v1/assistant/ask/", ask),
    path("api/v1/auth/forgot/", security.forgot),
    path("api/v1/auth/send-verification/", security.send_verification),
    path("api/v1/auth/verify/", security.verify),
    path("api/v1/auth/reset/", security.reset),
    path("api/v1/auth/change/", security.change),

    path("api/v1/me/", current_user, name="current-user"),
    path("api/v1/auth/login/", sign_in),
    path("api/v1/auth/logout/", sign_out),
    path("admin/", admin.site.urls),
    path("api/v1/", include("apps.registration.urls")),
    path("api/v1/", include("apps.reports.urls")),
    path("api/v1/", include("apps.payroll.urls")),
    path("api/v1/", include("apps.payments.urls")),
    path("api/v1/", include("apps.attendance.urls")),
    path("api/v1/", include("apps.timetable.urls")),
    path("api/v1/", include("apps.courses.urls")),
    path("api/v1/", include("apps.teachers.urls")),
    path("api/v1/", include("apps.students.urls")), 
]