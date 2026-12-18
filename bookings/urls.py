from django.urls import path

from . import views

app_name = 'bookings'

urlpatterns = [
    path('book/<slug:slug>/', views.book_event_view, name='book_event'),
    path('confirmation/<str:booking_id>/', views.booking_confirmation_view, name='confirmation'),
    path('my-bookings/', views.booking_history_view, name='history'),
    path('approve/<str:booking_id>/', views.approve_booking_view, name='approve'),
    path('cancel/<str:booking_id>/', views.cancel_booking_view, name='cancel'),
]
