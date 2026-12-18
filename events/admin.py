from django.contrib import admin

from .models import Category, Event


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'slug', 'icon')
    prepopulated_fields = {'slug': ('name',)}


@admin.register(Event)
class EventAdmin(admin.ModelAdmin):
    list_display = (
        'title',
        'category',
        'organizer',
        'date',
        'venue',
        'ticket_price',
        'available_tickets',
        'total_tickets',
        'is_featured',
        'status',
    )
    list_filter = ('status', 'is_featured', 'category', 'date')
    search_fields = ('title', 'venue', 'city', 'description')
    prepopulated_fields = {'slug': ('title',)}
