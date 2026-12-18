from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.db.models import F
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from events.models import Event
from .forms import BookingForm
from .models import Booking


@login_required
@require_POST
def book_event_view(request, slug):
    event = get_object_or_404(Event, slug=slug)

    if event.status != Event.STATUS_PUBLISHED:
        messages.error(request, 'This event is not open for booking.')
        return redirect('events:detail', slug=slug)

    form = BookingForm(request.POST, event=event)
    if not form.is_valid():
        for error_list in form.errors.values():
            for err in error_list:
                messages.error(request, err)
        return redirect('events:detail', slug=slug)

    quantity = form.cleaned_data['quantity']

    with transaction.atomic():
        locked_event = Event.objects.select_for_update().get(pk=event.pk)
        if locked_event.available_tickets <= 0:
            messages.error(request, 'Sorry, this event is sold out!')
            return redirect('events:detail', slug=slug)
        if quantity > locked_event.available_tickets:
            messages.error(
                request,
                f'Only {locked_event.available_tickets} ticket(s) remaining.',
            )
            return redirect('events:detail', slug=slug)

        Event.objects.filter(pk=locked_event.pk).update(
            available_tickets=F('available_tickets') - quantity
        )

        booking = form.save(commit=False)
        booking.user = request.user
        booking.event = locked_event
        booking.total_price = locked_event.ticket_price * quantity
        booking.status = Booking.STATUS_CONFIRMED
        booking.save()

    messages.success(
        request,
        f'Booking confirmed! Your booking ID is {booking.booking_id}.',
    )
    return redirect('bookings:confirmation', booking_id=booking.booking_id)


@login_required
def booking_confirmation_view(request, booking_id):
    booking = get_object_or_404(
        Booking.objects.select_related('event', 'event__category', 'user'),
        booking_id=booking_id,
    )
    if not (
        booking.user == request.user
        or request.user.is_admin_role
        or booking.event.organizer == request.user
    ):
        messages.error(request, 'You do not have permission to view this booking.')
        return redirect('dashboard:redirect')

    return render(request, 'bookings/confirmation.html', {'booking': booking})


@login_required
def booking_history_view(request):
    status_filter = request.GET.get('status', '').strip()
    bookings = Booking.objects.filter(user=request.user).select_related(
        'event', 'event__category'
    )
    if status_filter in (Booking.STATUS_CONFIRMED, Booking.STATUS_CANCELLED):
        bookings = bookings.filter(status=status_filter)

    return render(
        request,
        'bookings/history.html',
        {'bookings': bookings, 'status_filter': status_filter},
    )


@login_required
@require_POST
def approve_booking_view(request, booking_id):
    booking = get_object_or_404(Booking.objects.select_related('event'), booking_id=booking_id)

    if not (request.user.is_admin_role or booking.event.organizer == request.user):
        messages.error(request, 'You do not have permission to approve this booking.')
        return redirect('dashboard:redirect')

    if booking.is_confirmed:
        messages.info(request, f'Booking {booking.booking_id} is already confirmed.')
        return redirect(request.META.get('HTTP_REFERER', 'dashboard:admin_bookings'))

    with transaction.atomic():
        locked_booking = Booking.objects.select_for_update().get(pk=booking.pk)
        locked_event = Event.objects.select_for_update().get(pk=locked_booking.event_id)

        if locked_booking.is_cancelled:
            if locked_event.available_tickets < locked_booking.quantity:
                messages.error(
                    request,
                    f'Cannot approve {booking.booking_id}: only {locked_event.available_tickets} ticket(s) remaining.',
                )
                return redirect(request.META.get('HTTP_REFERER', 'dashboard:admin_bookings'))
            Event.objects.filter(pk=locked_event.pk).update(
                available_tickets=F('available_tickets') - locked_booking.quantity
            )

        locked_booking.status = Booking.STATUS_CONFIRMED
        locked_booking.cancelled_at = None
        locked_booking.save(update_fields=['status', 'cancelled_at'])

    messages.success(request, f'Booking {booking.booking_id} has been approved.')
    return redirect(request.META.get('HTTP_REFERER', 'dashboard:admin_bookings'))


@login_required
@require_POST
def cancel_booking_view(request, booking_id):
    booking = get_object_or_404(Booking.objects.select_related('event'), booking_id=booking_id)

    if not (
        booking.user == request.user
        or request.user.is_admin_role
        or booking.event.organizer == request.user
    ):
        messages.error(request, 'You do not have permission to cancel this booking.')
        return redirect('dashboard:redirect')

    if booking.is_cancelled:
        messages.info(request, 'This booking is already cancelled.')
        return redirect(request.META.get('HTTP_REFERER', 'bookings:history'))

    with transaction.atomic():
        locked_booking = Booking.objects.select_for_update().get(pk=booking.pk)
        if locked_booking.status in (Booking.STATUS_CONFIRMED, Booking.STATUS_PENDING):
            locked_booking.status = Booking.STATUS_CANCELLED
            locked_booking.cancelled_at = timezone.now()
            locked_booking.save(update_fields=['status', 'cancelled_at'])
            Event.objects.filter(pk=locked_booking.event_id).update(
                available_tickets=F('available_tickets') + locked_booking.quantity
            )

    messages.success(
        request,
        f'Booking {booking.booking_id} has been cancelled and tickets restored.',
    )
    return redirect(request.META.get('HTTP_REFERER', 'bookings:history'))
