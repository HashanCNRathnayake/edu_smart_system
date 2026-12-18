import json
from django.contrib.auth import authenticate, login, logout
from django.http import JsonResponse
from django.middleware.csrf import get_token
from django.views.decorators.csrf import csrf_protect
from django.views.decorators.http import require_GET, require_POST
from django.views.decorators.cache import never_cache


def profile(user):
    """Return account information and permissions for the authenticated user."""
    return {"username": user.get_username(), "name": user.get_full_name() or user.get_username(),
            "email": user.email,
            # A changed email address must be verified again.
            "email_verified": bool(user.email and user.email == user.verified_email),
            "is_staff": user.is_staff, "is_superuser": user.is_superuser,
            "groups": list(user.groups.values_list('name', flat=True)),
            "payroll_permissions": {"view": user.has_perm("payroll.view_payroll") and user.has_perm("payroll.view_salaryrate"), "rate": user.has_perm("payroll.add_salaryrate") and user.has_perm("payroll.change_salaryrate"), "generate": user.has_perm("payroll.add_payroll"), "change": user.has_perm("payroll.change_payroll")},
            "payment_permissions": {"view": user.has_perm("payments.view_invoice") and user.has_perm("payments.view_payment"), "issue": user.has_perm("payments.add_invoice"), "record": user.has_perm("payments.add_payment")},
            "attendance_permissions": {action: user.has_perm(f"attendance.{action}_attendance") for action in ("view", "add", "change")},
            "timetable_permissions": {model: {action: user.has_perm(f"timetable.{action}_{model}") for action in ("view", "add", "change")} for model in ("classroom", "scheduledclass")},
            "academic_permissions": {model: {action: user.has_perm(f"courses.{action}_{model}") for action in ("view", "add", "change")} for model in ("course", "batch", "enrolment")},
            "can_add_students": user.has_perm('students.add_student'),
            "can_change_students": user.has_perm('students.change_student'),
            "can_view_teachers": user.has_perm("teachers.view_teacher"),
            "can_add_teachers": user.has_perm("teachers.add_teacher"),
            "can_change_teachers": user.has_perm("teachers.change_teacher"),
            "can_view_students": user.has_perm('students.view_student')}


@never_cache
@require_GET
def current_user(request):
    return JsonResponse({"user": profile(request.user) if request.user.is_authenticated else None,
                         "csrfToken": get_token(request)})


@never_cache
@require_POST
@csrf_protect
def sign_in(request):
    try:
        data = json.loads(request.body)
        username, password = data['username'], data['password']
        if not isinstance(username, str) or not isinstance(password, str):
            raise ValueError()
    except (ValueError, KeyError, TypeError):
        return JsonResponse({'detail': 'Invalid login request.'}, status=400)
    user = authenticate(request, username=username, password=password)
    if user is None:
        return JsonResponse({'detail': 'Invalid username or password.'}, status=401)
    login(request, user)
    return JsonResponse({'user': profile(user), 'csrfToken': get_token(request)})


@never_cache
@require_POST
@csrf_protect
def sign_out(request):
    logout(request)
    return JsonResponse({'user': None, 'csrfToken': get_token(request)})
