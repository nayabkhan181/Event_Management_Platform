import uuid

from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models

from events.models import Event


def generate_booking_id() -> str:
    return f"EVT-{uuid.uuid4().hex[:8].upper()}"


class Booking(models.Model):
    """Ticket booking record for an event."""

    STATUS_PENDING = 'pending'
    STATUS_CONFIRMED = 'confirmed'
    STATUS_CANCELLED = 'cancelled'

    STATUS_CHOICES = [
        (STATUS_PENDING, 'Pending'),
        (STATUS_CONFIRMED, 'Confirmed'),
        (STATUS_CANCELLED, 'Cancelled'),
    ]

    booking_id = models.CharField(max_length=20, unique=True, editable=False)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='bookings',
    )
    event = models.ForeignKey(
        Event,
        on_delete=models.CASCADE,
        related_name='bookings',
    )
    quantity = models.PositiveIntegerField(
        default=1,
        validators=[MinValueValidator(1)],
    )
    total_price = models.DecimalField(max_digits=10, decimal_places=2)
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default=STATUS_CONFIRMED,
    )
    attendee_name = models.CharField(max_length=150)
    attendee_email = models.EmailField()
    notes = models.TextField(blank=True)
    booked_at = models.DateTimeField(auto_now_add=True)
    cancelled_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        ordering = ['-booked_at']

    def save(self, *args, **kwargs):
        if not self.booking_id:
            code = generate_booking_id()
            while Booking.objects.filter(booking_id=code).exists():
                code = generate_booking_id()
            self.booking_id = code
        super().save(*args, **kwargs)

    @property
    def is_pending(self) -> bool:
        return self.status == self.STATUS_PENDING

    @property
    def is_confirmed(self) -> bool:
        return self.status == self.STATUS_CONFIRMED

    @property
    def is_cancelled(self) -> bool:
        return self.status == self.STATUS_CANCELLED

    def __str__(self) -> str:
        return f"{self.booking_id} - {self.event.title} ({self.user.username})"
