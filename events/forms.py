from django import forms
from django.utils import timezone

from accounts.forms import BootstrapFormMixin
from .models import Category, Event


class EventForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = Event
        fields = (
            'title',
            'category',
            'description',
            'image',
            'date',
            'time',
            'venue',
            'city',
            'ticket_price',
            'total_tickets',
            'status',
        )
        widgets = {
            'date': forms.DateInput(attrs={'type': 'date'}),
            'time': forms.TimeInput(attrs={'type': 'time'}),
            'description': forms.Textarea(attrs={'rows': 4}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._style_fields()
        self.fields['title'].widget.attrs['placeholder'] = 'e.g., Global Tech Summit 2026'
        self.fields['venue'].widget.attrs['placeholder'] = 'e.g., Moscone Center Hall A'
        self.fields['city'].widget.attrs['placeholder'] = 'e.g., San Francisco'
        self.fields['ticket_price'].widget.attrs['step'] = '0.01'
        self.fields['ticket_price'].widget.attrs['min'] = '0'

    def clean_date(self):
        event_date = self.cleaned_data['date']
        if self.instance.pk is None and event_date < timezone.localdate():
            raise forms.ValidationError('Event date cannot be in the past.')
        return event_date

    def clean_total_tickets(self):
        total = self.cleaned_data['total_tickets']
        if self.instance.pk is not None:
            sold = self.instance.tickets_sold
            if total < sold:
                raise forms.ValidationError(
                    f'Total tickets cannot be less than tickets already sold ({sold}).'
                )
        return total


class CategoryForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = Category
        fields = ('name', 'icon', 'description')
        widgets = {
            'description': forms.Textarea(attrs={'rows': 2}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._style_fields()
