from django import forms

from accounts.forms import BootstrapFormMixin
from .models import Booking


class BookingForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = Booking
        fields = ('quantity', 'attendee_name', 'attendee_email', 'notes')
        widgets = {
            'notes': forms.Textarea(attrs={'rows': 2, 'placeholder': 'Optional dietary or accessibility notes'}),
        }

    def __init__(self, *args, event=None, **kwargs):
        self.event = event
        super().__init__(*args, **kwargs)
        self._style_fields()
        max_qty = 10
        if event is not None:
            max_qty = max(1, min(10, event.available_tickets))
        self.fields['quantity'].widget.attrs.update({'min': 1, 'max': max_qty})
        self.fields['attendee_name'].widget.attrs['placeholder'] = 'Full name for ticket'
        self.fields['attendee_email'].widget.attrs['placeholder'] = 'Email for confirmation'

    def clean_quantity(self):
        qty = self.cleaned_data['quantity']
        if qty < 1:
            raise forms.ValidationError('Please select at least 1 ticket.')
        if self.event is not None:
            if self.event.available_tickets <= 0:
                raise forms.ValidationError('Sorry, this event is sold out.')
            if qty > self.event.available_tickets:
                raise forms.ValidationError(
                    f'Only {self.event.available_tickets} ticket(s) remaining.'
                )
        return qty
