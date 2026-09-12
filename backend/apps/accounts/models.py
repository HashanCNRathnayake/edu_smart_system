from django.contrib.auth.models import AbstractUser


class User(AbstractUser):
    """
    Custom user model for the administrative system.

    Starting with Django's AbstractUser keeps Django's secure,
    battle-tested authentication features while allowing us to
    extend the user model as the system grows.
    """

    pass