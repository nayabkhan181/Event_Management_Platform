import json
from decimal import Decimal

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Count, Q, Sum
from django.db.models.functions import TruncMonth
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from accounts.decorators import admin_required, organizer_required
from accounts.models import User
from bookings.models import Booking
from events.forms import CategoryForm
from events.models import Category, Event


@login_required
def dashboard_redirect_view(request):
    if request.user.is_admin_role:
        return redirect('dashboard:admin')
    if request.user.is_organizer_role:
        return redirect('dashboard:organizer')
    return redirect('dashboard:user')


@admin_required
def admin_dashboard_view(request):
    today = timezone.localdate()
    total_users = User.objects.count()
    total_events = Event.objects.count()
    upcoming_events_qs = Event.objects.filter(
        status=Event.STATUS_PUBLISHED, date__gte=today
    ).select_related('category', 'organizer').order_by('date', 'time')
    upcoming_events_count = upcoming_events_qs.count()

    confirmed_bookings = Booking.objects.filter(status=Booking.STATUS_CONFIRMED)
    total_bookings = Booking.objects.count()
    confirmed_count = confirmed_bookings.count()
    pending_count = Booking.objects.filter(status=Booking.STATUS_PENDING).count()
    cancelled_count = Booking.objects.filter(status=Booking.STATUS_CANCELLED).count()
    total_revenue = confirmed_bookings.aggregate(total=Sum('total_price'))['total'] or Decimal('0.00')

    # Chart 1: Monthly Bookings & Revenue
    monthly_stats = (
        confirmed_bookings.annotate(month=TruncMonth('booked_at'))
        .values('month')
        .annotate(bookings_count=Count('id'), revenue=Sum('total_price'))
        .order_by('month')
    )
    month_labels = [
        item['month'].strftime('%b %Y') for item in monthly_stats if item['month'] is not None
    ]
    month_bookings = [item['bookings_count'] for item in monthly_stats if item['month'] is not None]
    month_revenue = [float(item['revenue'] or 0) for item in monthly_stats if item['month'] is not None]

    # Chart 2: Events by Category
    category_stats = Category.objects.annotate(event_count=Count('events')).order_by('-event_count')
    category_labels = [c.name for c in category_stats]
    category_counts = [c.event_count for c in category_stats]

    chart_data = {
        'month_labels': month_labels or ['No Data'],
        'month_bookings': month_bookings or [0],
        'month_revenue': month_revenue or [0],
        'category_labels': category_labels or ['Uncategorized'],
        'category_counts': category_counts or [0],
        'status_counts': [confirmed_count, pending_count, cancelled_count],
    }

    recent_events = Event.objects.select_related('category', 'organizer').order_by('-created_at')[:5]
    recent_bookings = Booking.objects.select_related('user', 'event').order_by('-booked_at')[:6]
    recent_users = User.objects.order_by('-date_joined')[:5]

    return render(
        request,
        'dashboard/admin_dashboard.html',
        {
            'total_users': total_users,
            'total_events': total_events,
            'upcoming_events_count': upcoming_events_count,
            'upcoming_events_list': upcoming_events_qs[:5],
            'total_bookings': total_bookings,
            'confirmed_count': confirmed_count,
            'pending_count': pending_count,
            'cancelled_count': cancelled_count,
            'total_revenue': total_revenue,
            'recent_events': recent_events,
            'recent_bookings': recent_bookings,
            'recent_users': recent_users,
            'chart_data_json': json.dumps(chart_data),
        },
    )


@admin_required
def admin_users_view(request):
    query = request.GET.get('q', '').strip()
    role_filter = request.GET.get('role', '').strip()
    users = User.objects.order_by('-date_joined')

    if query:
        users = users.filter(
            Q(username__icontains=query)
            | Q(email__icontains=query)
            | Q(first_name__icontains=query)
            | Q(last_name__icontains=query)
        )
    if role_filter:
        users = users.filter(role=role_filter)

    return render(
        request,
        'dashboard/admin_users.html',
        {
            'users': users,
            'query': query,
            'role_filter': role_filter,
            'role_choices': User.ROLE_CHOICES,
        },
    )


@admin_required
@require_POST
def admin_update_user_role_view(request, user_id):
    target_user = get_object_or_404(User, pk=user_id)
    new_role = request.POST.get('role')
    if new_role in dict(User.ROLE_CHOICES):
        if target_user == request.user and new_role != User.ROLE_ADMIN:
            messages.error(request, 'You cannot remove your own admin role.')
        else:
            target_user.role = new_role
            target_user.save(update_fields=['role'])
            messages.success(
                request,
                f'Updated role for {target_user.username} to {target_user.get_role_display()}.',
            )
    return redirect('dashboard:admin_users')


@admin_required
@require_POST
def admin_toggle_user_active_view(request, user_id):
    target_user = get_object_or_404(User, pk=user_id)
    if target_user == request.user:
        messages.error(request, 'You cannot deactivate your own account.')
    else:
        target_user.is_active = not target_user.is_active
        target_user.save(update_fields=['is_active'])
        state = 'activated' if target_user.is_active else 'deactivated'
        messages.success(request, f'User {target_user.username} has been {state}.')
    return redirect('dashboard:admin_users')


@organizer_required
def admin_events_view(request):
    query = request.GET.get('q', '').strip()
    status_filter = request.GET.get('status', '').strip()
    category_filter = request.GET.get('category', '').strip()

    events = Event.objects.select_related('category', 'organizer').order_by('-created_at')
    if not request.user.is_admin_role:
        events = events.filter(organizer=request.user)

    if query:
        events = events.filter(
            Q(title__icontains=query) | Q(venue__icontains=query) | Q(city__icontains=query)
        )
    if status_filter:
        events = events.filter(status=status_filter)
    if category_filter:
        events = events.filter(category__slug=category_filter)

    return render(
        request,
        'dashboard/admin_events.html',
        {
            'events': events,
            'query': query,
            'status_filter': status_filter,
            'category_filter': category_filter,
            'categories': Category.objects.all(),
            'status_choices': Event.STATUS_CHOICES,
        },
    )


@admin_required
@require_POST
def admin_toggle_event_featured_view(request, slug):
    event = get_object_or_404(Event, slug=slug)
    event.is_featured = not event.is_featured
    event.save(update_fields=['is_featured'])
    state = 'featured' if event.is_featured else 'removed from featured'
    messages.success(request, f'"{event.title}" {state}.')
    return redirect('dashboard:admin_events')


@organizer_required
@require_POST
def toggle_event_publish_view(request, slug):
    event = get_object_or_404(Event, slug=slug)
    if not (request.user.is_admin_role or event.organizer == request.user):
        messages.error(request, 'You do not have permission to modify this event.')
        return redirect('dashboard:redirect')

    if event.status == Event.STATUS_PUBLISHED:
        event.status = Event.STATUS_DRAFT
        msg = f'"{event.title}" has been unpublished (moved to Draft).'
    else:
        event.status = Event.STATUS_PUBLISHED
        msg = f'"{event.title}" is now published!'

    event.save(update_fields=['status'])
    messages.success(request, msg)
    return redirect('dashboard:admin_events')


@organizer_required
def admin_bookings_view(request):
    query = request.GET.get('q', '').strip()
    status_filter = request.GET.get('status', '').strip()
    bookings = Booking.objects.select_related('user', 'event').order_by('-booked_at')

    if not request.user.is_admin_role:
        bookings = bookings.filter(event__organizer=request.user)

    if query:
        bookings = bookings.filter(
            Q(booking_id__icontains=query)
            | Q(attendee_name__icontains=query)
            | Q(attendee_email__icontains=query)
            | Q(event__title__icontains=query)
        )
    if status_filter:
        bookings = bookings.filter(status=status_filter)

    return render(
        request,
        'dashboard/admin_bookings.html',
        {
            'bookings': bookings,
            'query': query,
            'status_filter': status_filter,
            'status_choices': Booking.STATUS_CHOICES,
        },
    )


@organizer_required
def attendees_list_view(request):
    query = request.GET.get('q', '').strip()
    event_slug = request.GET.get('event', '').strip()

    bookings = Booking.objects.select_related('event', 'user').order_by('-booked_at')
    events_qs = Event.objects.order_by('-date')
    if not request.user.is_admin_role:
        bookings = bookings.filter(event__organizer=request.user)
        events_qs = events_qs.filter(organizer=request.user)

    if query:
        bookings = bookings.filter(
            Q(attendee_name__icontains=query)
            | Q(attendee_email__icontains=query)
            | Q(booking_id__icontains=query)
            | Q(event__title__icontains=query)
        )
    if event_slug:
        bookings = bookings.filter(event__slug=event_slug)

    confirmed = bookings.filter(status=Booking.STATUS_CONFIRMED)
    total_attendees = confirmed.aggregate(qty=Sum('quantity'))['qty'] or 0

    return render(
        request,
        'dashboard/attendees_list.html',
        {
            'bookings': bookings,
            'events': events_qs,
            'query': query,
            'selected_event': event_slug,
            'total_attendees': total_attendees,
        },
    )


@organizer_required
def reports_analytics_view(request):
    events_qs = Event.objects.select_related('category')
    bookings_qs = Booking.objects.select_related('event', 'event__category')
    if not request.user.is_admin_role:
        events_qs = events_qs.filter(organizer=request.user)
        bookings_qs = bookings_qs.filter(event__organizer=request.user)

    confirmed = bookings_qs.filter(status=Booking.STATUS_CONFIRMED)
    total_revenue = confirmed.aggregate(total=Sum('total_price'))['total'] or Decimal('0.00')
    total_tickets_sold = confirmed.aggregate(qty=Sum('quantity'))['qty'] or 0

    # Top events by revenue
    top_events = (
        events_qs.annotate(
            revenue=Sum('bookings__total_price', filter=Q(bookings__status=Booking.STATUS_CONFIRMED)),
            sold=Sum('bookings__quantity', filter=Q(bookings__status=Booking.STATUS_CONFIRMED)),
        )
        .order_by('-revenue')[:6]
    )

    monthly_stats = (
        confirmed.annotate(month=TruncMonth('booked_at'))
        .values('month')
        .annotate(bookings_count=Count('id'), revenue=Sum('total_price'))
        .order_by('month')
    )

    analytics_data = {
        'month_labels': [m['month'].strftime('%b %Y') for m in monthly_stats if m['month']] or ['No Data'],
        'month_revenue': [float(m['revenue'] or 0) for m in monthly_stats if m['month']] or [0],
        'month_bookings': [m['bookings_count'] for m in monthly_stats if m['month']] or [0],
        'event_labels': [e.title[:22] for e in top_events] or ['No Events'],
        'event_revenues': [float(e.revenue or 0) for e in top_events] or [0],
    }

    return render(
        request,
        'dashboard/reports_analytics.html',
        {
            'total_revenue': total_revenue,
            'total_tickets_sold': total_tickets_sold,
            'total_events': events_qs.count(),
            'confirmed_count': confirmed.count(),
            'top_events': top_events,
            'analytics_data_json': json.dumps(analytics_data),
        },
    )


@admin_required
def admin_categories_view(request):
    if request.method == 'POST':
        form = CategoryForm(request.POST)
        if form.is_valid():
            cat = form.save()
            messages.success(request, f'Category "{cat.name}" added.')
            return redirect('dashboard:admin_categories')
    else:
        form = CategoryForm()

    categories = Category.objects.annotate(event_count=Count('events')).order_by('name')
    return render(
        request,
        'dashboard/admin_categories.html',
        {'categories': categories, 'form': form},
    )


@organizer_required
def organizer_dashboard_view(request):
    my_events = (
        Event.objects.filter(organizer=request.user)
        .select_related('category')
        .order_by('-created_at')
    )
    today = timezone.localdate()
    published_events_count = my_events.filter(status=Event.STATUS_PUBLISHED).count()
    upcoming_reminders = my_events.filter(
        date__gte=today, status=Event.STATUS_PUBLISHED
    ).order_by('date', 'time')[:4]

    all_event_bookings = Booking.objects.filter(
        event__organizer=request.user
    ).select_related('event', 'user')

    confirmed_bookings = all_event_bookings.filter(status=Booking.STATUS_CONFIRMED)
    total_tickets_sold = confirmed_bookings.aggregate(qty=Sum('quantity'))['qty'] or 0
    total_revenue = confirmed_bookings.aggregate(total=Sum('total_price'))['total'] or Decimal('0.00')

    # Best-performing events & chart data
    best_performing_events = (
        my_events.annotate(
            revenue=Sum('bookings__total_price', filter=Q(bookings__status=Booking.STATUS_CONFIRMED)),
            sold=Sum('bookings__quantity', filter=Q(bookings__status=Booking.STATUS_CONFIRMED)),
        )
        .order_by('-revenue', '-sold')[:5]
    )
    sales_chart_data = {
        'labels': [e.title[:20] for e in best_performing_events] or ['No Events'],
        'sold': [int(e.sold or 0) for e in best_performing_events] or [0],
        'revenue': [float(e.revenue or 0) for e in best_performing_events] or [0],
    }

    # Recent Ticket Bookings with Search, Sorting & Pagination
    booking_query = request.GET.get('bq', '').strip()
    booking_sort = request.GET.get('bsort', '-booked_at').strip()
    allowed_sorts = {
        '-booked_at': '-booked_at',
        'booked_at': 'booked_at',
        '-total_price': '-total_price',
        'total_price': 'total_price',
        '-quantity': '-quantity',
        'status': 'status',
    }
    order_field = allowed_sorts.get(booking_sort, '-booked_at')

    bookings_qs = all_event_bookings
    if booking_query:
        bookings_qs = bookings_qs.filter(
            Q(booking_id__icontains=booking_query)
            | Q(attendee_name__icontains=booking_query)
            | Q(attendee_email__icontains=booking_query)
            | Q(event__title__icontains=booking_query)
        )
    bookings_qs = bookings_qs.order_by(order_field)

    paginator = Paginator(bookings_qs, 6)
    bookings_page = paginator.get_page(request.GET.get('bpage'))

    return render(
        request,
        'dashboard/organizer_dashboard.html',
        {
            'my_events': my_events,
            'total_events': my_events.count(),
            'published_events_count': published_events_count,
            'upcoming_reminders': upcoming_reminders,
            'total_tickets_sold': total_tickets_sold,
            'total_revenue': total_revenue,
            'best_performing_events': best_performing_events,
            'sales_chart_json': json.dumps(sales_chart_data),
            'bookings_page': bookings_page,
            'booking_query': booking_query,
            'booking_sort': booking_sort,
        },
    )


@organizer_required
def organizer_event_attendees_view(request, slug):
    event = get_object_or_404(Event, slug=slug)
    if not (event.organizer == request.user or request.user.is_admin_role):
        messages.error(request, 'You can only view attendees for your own events.')
        return redirect('dashboard:organizer')

    bookings = Booking.objects.filter(event=event).select_related('user').order_by('-booked_at')
    confirmed_bookings = bookings.filter(status=Booking.STATUS_CONFIRMED)
    total_attendees = confirmed_bookings.aggregate(qty=Sum('quantity'))['qty'] or 0
    event_revenue = confirmed_bookings.aggregate(total=Sum('total_price'))['total'] or Decimal('0.00')

    return render(
        request,
        'dashboard/organizer_attendees.html',
        {
            'event': event,
            'bookings': bookings,
            'total_attendees': total_attendees,
            'event_revenue': event_revenue,
        },
    )


@login_required
def user_dashboard_view(request):
    today = timezone.localdate()
    user_bookings = Booking.objects.filter(user=request.user).select_related(
        'event', 'event__category'
    )
    upcoming_bookings = user_bookings.filter(
        status=Booking.STATUS_CONFIRMED,
        event__date__gte=today,
    ).order_by('event__date', 'event__time')

    confirmed_bookings = user_bookings.filter(status=Booking.STATUS_CONFIRMED)
    total_tickets = confirmed_bookings.aggregate(qty=Sum('quantity'))['qty'] or 0
    total_spent = confirmed_bookings.aggregate(total=Sum('total_price'))['total'] or Decimal('0.00')

    recommended_events = (
        Event.objects.filter(status=Event.STATUS_PUBLISHED, date__gte=today)
        .exclude(bookings__user=request.user, bookings__status=Booking.STATUS_CONFIRMED)
        .select_related('category')
        .order_by('date')[:3]
    )

    return render(
        request,
        'dashboard/user_dashboard.html',
        {
            'upcoming_bookings': upcoming_bookings,
            'recent_history': user_bookings[:6],
            'total_bookings': confirmed_bookings.count(),
            'total_tickets': total_tickets,
            'total_spent': total_spent,
            'recommended_events': recommended_events,
        },
    )
