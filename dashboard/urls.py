from django.urls import path

from . import views

app_name = 'dashboard'

urlpatterns = [
    path('', views.dashboard_redirect_view, name='redirect'),
    # Admin Dashboard
    path('admin/', views.admin_dashboard_view, name='admin'),
    path('admin/users/', views.admin_users_view, name='admin_users'),
    path('admin/users/<int:user_id>/role/', views.admin_update_user_role_view, name='admin_user_role'),
    path('admin/users/<int:user_id>/toggle-active/', views.admin_toggle_user_active_view, name='admin_user_toggle'),
    path('admin/events/', views.admin_events_view, name='admin_events'),
    path('admin/events/<slug:slug>/toggle-featured/', views.admin_toggle_event_featured_view, name='admin_event_featured'),
    path('admin/events/<slug:slug>/toggle-publish/', views.toggle_event_publish_view, name='event_toggle_publish'),
    path('admin/bookings/', views.admin_bookings_view, name='admin_bookings'),
    path('admin/categories/', views.admin_categories_view, name='admin_categories'),
    path('attendees/', views.attendees_list_view, name='attendees'),
    path('reports/', views.reports_analytics_view, name='reports'),
    # Organizer Dashboard
    path('organizer/', views.organizer_dashboard_view, name='organizer'),
    path('organizer/event/<slug:slug>/attendees/', views.organizer_event_attendees_view, name='organizer_attendees'),
    # User Dashboard
    path('user/', views.user_dashboard_view, name='user'),
]
