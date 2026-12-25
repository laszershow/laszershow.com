"""Forms for lightweight registration, profile editing, score claiming, and account deletion."""
import re

from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import UserCreationForm

User = get_user_model()

USERNAME_RE = re.compile(r"^[a-zA-Z0-9][a-zA-Z0-9_-]{2,23}$")

RESERVED_USERNAMES = {
    "admin",
    "administrator",
    "root",
    "staff",
    "superuser",
    "moderator",
    "mod",
    "support",
    "help",
    "system",
    "guest",
    "anonymous",
    "laszer",
    "laszershow",
    "laszercade",
    "laszerfocus",
    "laszerlab",
    "laszerpulse",
    "api",
    "metrics",
    "login",
    "logout",
    "signup",
    "register",
    "settings",
    "profile",
    "account",
    "accounts",
}

BLOCKED_SUBSTRINGS = (
    "fuck",
    "shit",
    "cunt",
    "bitch",
    "nigger",
    "faggot",
    "retard",
    "nazi",
)


class SignupForm(UserCreationForm):
    """Lightweight signup with honeypot, reserved-name/profanity check, and optional callsign claim."""

    email = forms.EmailField(
        required=False,
        help_text="Optional — only used if you ever need a password reset.",
    )
    website = forms.CharField(
        required=False,
        label="Website",
        widget=forms.TextInput(attrs={"tabindex": "-1", "autocomplete": "off"}),
    )
    guest_callsign = forms.CharField(
        required=False,
        max_length=24,
        widget=forms.HiddenInput(),
    )
    claim_guest_scores = forms.BooleanField(
        required=False,
        initial=True,
        label="Claim my browser's guest arcade callsign scores",
    )

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ("username", "email")

    def clean_website(self):
        value = (self.cleaned_data.get("website") or "").strip()
        if value:
            raise forms.ValidationError("Spam submission detected.")
        return ""

    def clean_username(self):
        username = (self.cleaned_data.get("username") or "").strip()
        if not USERNAME_RE.match(username):
            raise forms.ValidationError(
                "Username must be 3–24 characters using letters, numbers, underscores, or hyphens."
            )
        lowered = username.lower()
        if lowered in RESERVED_USERNAMES:
            raise forms.ValidationError("That username is reserved. Please pick another.")
        for bad in BLOCKED_SUBSTRINGS:
            if bad in lowered:
                raise forms.ValidationError("Please choose a different username.")
        if User.objects.filter(username__iexact=username).exists():
            raise forms.ValidationError("That username is already taken.")
        return username


class ProfileUpdateForm(forms.Form):
    """Update optional email and public bio."""

    email = forms.EmailField(
        required=False,
        help_text="Optional — used only for password resets.",
    )
    bio = forms.CharField(
        required=False,
        max_length=280,
        widget=forms.Textarea(attrs={"rows": 3, "placeholder": "A short line about you..."}),
    )


class ClaimCallsignForm(forms.Form):
    """Claim past unowned guest ArcadeScore rows matching a callsign."""

    callsign = forms.CharField(
        max_length=24,
        label="Guest callsign",
        widget=forms.TextInput(attrs={"placeholder": "e.g. NEON-42"}),
    )

    def clean_callsign(self):
        value = (self.cleaned_data.get("callsign") or "").strip()
        if len(value) < 2:
            raise forms.ValidationError("Enter the guest callsign shown on your arcade leaderboard.")
        return value


class DeleteAccountForm(forms.Form):
    """Require current password and explicit DELETE confirmation."""

    confirm_text = forms.CharField(
        max_length=16,
        label="Type DELETE to confirm",
        widget=forms.TextInput(attrs={"placeholder": "DELETE", "autocomplete": "off"}),
    )
    password = forms.CharField(
        label="Current password",
        widget=forms.PasswordInput(attrs={"autocomplete": "current-password"}),
    )

    def __init__(self, user, *args, **kwargs):
        self.user = user
        super().__init__(*args, **kwargs)

    def clean_confirm_text(self):
        value = (self.cleaned_data.get("confirm_text") or "").strip()
        if value != "DELETE":
            raise forms.ValidationError("Type DELETE in all caps to confirm account deletion.")
        return value

    def clean_password(self):
        password = self.cleaned_data.get("password") or ""
        if not self.user.check_password(password):
            raise forms.ValidationError("Incorrect password.")
        return password
