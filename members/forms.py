from django import forms
from .models import MemberProfile


class MemberProfileForm(forms.ModelForm):
    class Meta:
        model = MemberProfile
        fields = [
            'full_name', 'professional_title', 'organization', 'discipline',
            'experience_level', 'location', 'bio', 'avatar_url',
            'github_url', 'linkedin_url', 'portfolio_url',
            'profile_visibility', 'show_email', 'show_phone',
        ]

    def clean_full_name(self):
        name = (self.cleaned_data.get('full_name') or '').strip()
        if not name:
            raise forms.ValidationError("Full name cannot be empty.")
        return name
