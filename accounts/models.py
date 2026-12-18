from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    """Custom user model supporting Admin, Organizer, and User roles."""

    ROLE_ADMIN = 'admin'
    ROLE_ORGANIZER = 'organizer'
    ROLE_USER = 'user'

    ROLE_CHOICES = [
        (ROLE_USER, 'Attendee / User'),
        (ROLE_ORGANIZER, 'Event Organizer'),
        (ROLE_ADMIN, 'Platform Admin'),
    ]

    email = models.EmailField(unique=True)
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default=ROLE_USER)
    phone = models.CharField(max_length=20, blank=True)
    organization_name = models.CharField(max_length=120, blank=True)
    bio = models.TextField(blank=True)
    avatar = models.ImageField(upload_to='avatars/', blank=True, null=True)

    @property
    def is_admin_role(self) -> bool:
        return self.is_superuser or self.role == self.ROLE_ADMIN

    @property
    def is_organizer_role(self) -> bool:
        return self.role == self.ROLE_ORGANIZER

    @property
    def is_attendee_role(self) -> bool:
        return self.role == self.ROLE_USER and not self.is_superuser

    def get_display_name(self) -> str:
        full_name = self.get_full_name().strip()
        return full_name or self.username

    def __str__(self) -> str:
        return f"{self.username} ({self.get_role_display()})"
