from django import forms
from .models import Event, EventCategory, EventStatus, EventMode, EventAudienceRole


class EventForm(forms.ModelForm):
    class Meta:
        model = Event
        fields = [
            'title', 'description', 'category', 'audience_role', 'event_mode',
            'meeting_url', 'meeting_platform', 'meeting_passcode', 'is_live_now',
            'start_datetime', 'end_datetime', 'venue', 'capacity', 'status',
            'cover_image_url',
        ]

    def clean_capacity(self):
        capacity = self.cleaned_data.get('capacity')
        if capacity is None or capacity < 1:
            raise forms.ValidationError("Capacity must be at least 1 seat.")
        return capacity

    def clean(self):
        cleaned = super().clean()
        start = cleaned.get('start_datetime')
        end = cleaned.get('end_datetime')
        if start and end and end <= start:
            raise forms.ValidationError("End date & time must be after start date & time.")
        return cleaned
