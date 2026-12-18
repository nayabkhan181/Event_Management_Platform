from django.urls import path

from . import views

app_name = 'events'

urlpatterns = [
    path('home/', views.home_view, name='home'),
    path('events/', views.event_list_view, name='list'),
    path('events/create/', views.event_create_view, name='create'),
    path('events/<slug:slug>/', views.event_detail_view, name='detail'),
    path('events/<slug:slug>/edit/', views.event_edit_view, name='edit'),
    path('events/<slug:slug>/delete/', views.event_delete_view, name='delete'),
]
