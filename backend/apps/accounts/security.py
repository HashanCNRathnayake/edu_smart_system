import json
import logging
from functools import wraps
from django.conf import settings
from django.contrib.auth import get_user_model, update_session_auth_hash
from django.contrib.auth.tokens import PasswordResetTokenGenerator, default_token_generator
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.cache import cache
from django.core.mail import send_mail
from django.db import transaction
from django.http import JsonResponse
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode, urlsafe_base64_decode
from django.views.decorators.csrf import csrf_protect
from django.views.decorators.http import require_POST
from django.views.decorators.cache import never_cache
from hashlib import sha256
from urllib.parse import urlencode

User = get_user_model()
logger = logging.getLogger(__name__)

class EmailToken(PasswordResetTokenGenerator):
    key_salt = 'edusmart.email.verification'
    def _make_hash_value(self, user, timestamp):
        return super()._make_hash_value(user, timestamp) + user.verified_email

email_token = EmailToken()

def endpoint(fn):
    @never_cache
    @require_POST
    @csrf_protect
    @wraps(fn)
    def wrapped(request):
        key = 'security:' + fn.__name__ + ':' + sha256(request.META.get('REMOTE_ADDR', '').encode()).hexdigest()
        if not cache.add(key, 1, 900) and cache.incr(key) > 20:
            return JsonResponse({'detail': 'Too many requests. Try again later.'}, status=429)
        try:
            data = json.loads(request.body)
            if not isinstance(data, dict) or any(not isinstance(v, str) or len(v)>4096 for v in data.values()):
                raise ValueError()
            return fn(request, data)
        except (ValueError, TypeError, KeyError, OverflowError):
            return JsonResponse({'detail': 'Invalid request.'}, status=400)
        except ValidationError as exc:
            return JsonResponse({'detail': ' '.join(exc.messages)}, status=400)
    return wrapped

def reply(message, status=200):
    return JsonResponse({'detail': message}, status=status)

def mail(user, kind, generator):
    url = settings.FRONTEND_URL.rstrip('/') + '/?' + urlencode({'action':kind,'uid':urlsafe_base64_encode(force_bytes(user.pk)), 'token':generator.make_token(user)})
    send_mail('EduSmart account security', 'Open this link to continue: ' + url + '\nIgnore this message if you did not request it.', settings.DEFAULT_FROM_EMAIL, [user.email])

def verified(user):
    return bool(user.email and user.email == user.verified_email)

@endpoint
def forgot(request, data):
    email = data.get('email','').strip()
    if email:
        for user in User.objects.filter(email__iexact=email, is_active=True):
            if verified(user) and user.has_usable_password():
                try: mail(user, 'reset', default_token_generator)
                except Exception: logger.exception('Password recovery email delivery failed')
    return reply('If an eligible account exists, a reset link will be sent.')

@endpoint
def send_verification(request, data):
    user = request.user
    if not user.is_authenticated: return reply('Sign in first.', 403)
    if not user.email: return reply('Ask your administrator to add your email address.', 400)
    if verified(user): return reply('Email already verified.')
    try: mail(user, 'verify', email_token)
    except Exception:
        logger.exception('Verification email delivery failed')
        return reply('Email delivery failed. Contact your administrator.', 503)
    return reply('Verification link sent.')

def token_user(data, generator):
    try: user = User.objects.select_for_update().get(pk=urlsafe_base64_decode(data['uid']).decode(), is_active=True)
    except (User.DoesNotExist, ValueError, TypeError, OverflowError, UnicodeError): return None
    return user if generator.check_token(user, data.get('token','')) else None

@endpoint
@transaction.atomic
def verify(request, data):
    user = token_user(data, email_token)
    if not user or not user.email: return reply('Invalid or expired link.', 400)
    user.verified_email = user.email
    user.save(update_fields=['verified_email'])
    return reply('Email verified. You may sign in.')

def new_password(user, data):
    password = data.get('password','')
    if password != data.get('confirm',''): raise ValidationError('Passwords do not match.')
    validate_password(password, user)
    user.set_password(password)
    user.save(update_fields=['password'])

@endpoint
@transaction.atomic
def reset(request, data):
    user = token_user(data, default_token_generator)
    if not user or not verified(user): return reply('Invalid or expired link.', 400)
    new_password(user, data)
    return reply('Password reset. Sign in with your new password.')

@endpoint
@transaction.atomic
def change(request, data):
    if not request.user.is_authenticated: return reply('Sign in first.', 403)
    user = User.objects.select_for_update().get(pk=request.user.pk)
    if not user.check_password(data.get('current','')): return reply('Current password is incorrect.', 400)
    new_password(user, data)
    update_session_auth_hash(request, user)
    return reply('Password changed.')
