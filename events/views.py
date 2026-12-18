from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from accounts.decorators import organizer_required
from bookings.forms import BookingForm
from bookings.models import Booking
from .forms import EventForm
from .models import Category, Event


def home_view(request):
    today = timezone.localdate()
    published_events = Event.objects.filter(status=Event.STATUS_PUBLISHED).select_related(
        'category', 'organizer'
    )

    featured_events = published_events.filter(
        is_featured=True, date__gte=today
    )[:3]
    if not featured_events:
        featured_events = published_events.filter(date__gte=today)[:3]

    upcoming_events = published_events.filter(date__gte=today).order_by('date', 'time')[:6]

    categories = Category.objects.annotate(
        event_count=Count(
            'events',
            filter=Q(events__status=Event.STATUS_PUBLISHED, events__date__gte=today),
        )
    )

    stats = {
        'total_events': published_events.count(),
        'upcoming_count': published_events.filter(date__gte=today).count(),
        'total_bookings': Booking.objects.filter(status=Booking.STATUS_CONFIRMED).count(),
        'total_categories': Category.objects.count(),
    }

    return render(
        request,
        'events/home.html',
        {
            'featured_events': featured_events,
            'upcoming_events': upcoming_events,
            'categories': categories,
            'stats': stats,
        },
    )


def event_list_view(request):
    events = Event.objects.filter(status=Event.STATUS_PUBLISHED).select_related(
        'category', 'organizer'
    )

    query = request.GET.get('q', '').strip()
    category_slug = request.GET.get('category', '').strip()
    price_filter = request.GET.get('price', '').strip()
    timeframe = request.GET.get('timeframe', 'upcoming').strip()
    sort_by = request.GET.get('sort', 'date').strip()

    if query:
        events = events.filter(
            Q(title__icontains=query)
            | Q(description__icontains=query)
            | Q(venue__icontains=query)
            | Q(city__icontains=query)
        )

    if category_slug:
        events = events.filter(category__slug=category_slug)

    if price_filter == 'free':
        events = events.filter(ticket_price=0)
    elif price_filter == 'paid':
        events = events.filter(ticket_price__gt=0)

    today = timezone.localdate()
    if timeframe == 'upcoming':
        events = events.filter(date__gte=today)
    elif timeframe == 'past':
        events = events.filter(date__lt=today)

    if sort_by == 'price_asc':
        events = events.order_by('ticket_price', 'date')
    elif sort_by == 'price_desc':
        events = events.order_by('-ticket_price', 'date')
    elif sort_by == 'newest':
        events = events.order_by('-created_at')
    else:
        events = events.order_by('date', 'time')

    paginator = Paginator(events, 9)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    categories = Category.objects.all()

    return render(
        request,
        'events/event_list.html',
        {
            'page_obj': page_obj,
            'categories': categories,
            'query': query,
            'selected_category': category_slug,
            'price_filter': price_filter,
            'timeframe': timeframe,
            'sort_by': sort_by,
        },
    )


def event_detail_view(request, slug):
    event = get_object_or_404(
        Event.objects.select_related('category', 'organizer'),
        slug=slug,
    )
    if event.status != Event.STATUS_PUBLISHED:
        if not (
            request.user.is_authenticated
            and (request.user == event.organizer or request.user.is_admin_role)
        ):
            messages.error(request, 'This event is not currently available.')
            return redirect('events:list')

    booking_form = BookingForm(
        initial={
            'attendee_name': request.user.get_display_name() if request.user.is_authenticated else '',
            'attendee_email': request.user.email if request.user.is_authenticated else '',
            'quantity': 1,
        },
        event=event,
    )

    related_events = (
        Event.objects.filter(
            status=Event.STATUS_PUBLISHED,
            category=event.category,
            date__gte=timezone.localdate(),
        )
        .exclude(pk=event.pk)[:3]
    )

    return render(
        request,
        'events/event_detail.html',
        {
            'event': event,
            'booking_form': booking_form,
            'related_events': related_events,
        },
    )


@organizer_required
def event_create_view(request):
    if request.method == 'POST':
        form = EventForm(request.POST, request.FILES)
        if form.is_valid():
            event = form.save(commit=False)
            event.organizer = request.user
            event.available_tickets = event.total_tickets
            event.save()
            messages.success(request, f'Event "{event.title}" has been created!')
            if request.user.is_admin_role:
                return redirect('dashboard:admin_events')
            return redirect('dashboard:organizer')
    else:
        form = EventForm()

    return render(
        request,
        'events/event_form.html',
        {'form': form, 'is_edit': False},
    )


@organizer_required
def event_edit_view(request, slug):
    event = get_object_or_404(Event, slug=slug)
    if not (event.organizer == request.user or request.user.is_admin_role):
        messages.error(request, 'You can only edit events that you created.')
        return redirect('dashboard:redirect')

    sold_before = event.tickets_sold

    if request.method == 'POST':
        form = EventForm(request.POST, request.FILES, instance=event)
        if form.is_valid():
            updated_event = form.save(commit=False)
            updated_event.available_tickets = max(0, updated_event.total_tickets - sold_before)
            updated_event.save()
            messages.success(request, f'Event "{updated_event.title}" has been updated!')
            if request.user.is_admin_role:
                return redirect('dashboard:admin_events')
            return redirect('dashboard:organizer')
    else:
        form = EventForm(instance=event)

    return render(
        request,
        'events/event_form.html',
        {'form': form, 'event': event, 'is_edit': True},
    )


@organizer_required
def event_delete_view(request, slug):
    event = get_object_or_404(Event, slug=slug)
    if not (event.organizer == request.user or request.user.is_admin_role):
        messages.error(request, 'You can only delete events that you created.')
        return redirect('dashboard:redirect')

    if request.method == 'POST':
        title = event.title
        event.delete()
        messages.success(request, f'Event "{title}" has been deleted.')
        if request.user.is_admin_role:
            return redirect('dashboard:admin_events')
        return redirect('dashboard:organizer')

    return render(request, 'events/event_confirm_delete.html', {'event': event})
