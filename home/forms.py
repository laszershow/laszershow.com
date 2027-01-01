"""Forms for the home app (spam-protected /about/ contact & feedback form)."""
from django import forms
from home.models import ContactSubmission


class ContactForm(forms.Form):
    """Lightweight contact form with hidden honeypot field."""

    name = forms.CharField(
        max_length=80,
        widget=forms.TextInput(attrs={"placeholder": "Your name or callsign"}),
    )
    email = forms.EmailField(
        required=False,
        widget=forms.EmailInput(attrs={"placeholder": "you@example.com (optional)"}),
    )
    topic = forms.ChoiceField(choices=ContactSubmission.Topic.choices)
    message = forms.CharField(
        min_length=10,
        max_length=2000,
        widget=forms.Textarea(
            attrs={"rows": 5, "placeholder": "Share a bug, game idea, or question..."}
        ),
    )
    # Hidden anti-spam honeypot (must stay blank)
    website = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={"tabindex": "-1", "autocomplete": "off"}),
    )

    def clean_name(self):
        return (self.cleaned_data.get("name") or "").strip()

    def clean_message(self):
        return (self.cleaned_data.get("message") or "").strip()
