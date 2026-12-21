"""Reusable Django admin form and mixin helpers for opt-in homepage feed publishing."""
from django import forms
from home.models import SiteUpdate

FEED_ANNOUNCEMENT_CHOICES = [
    ("", "Don't publish to home feed"),
    (SiteUpdate.Significance.MAJOR, "Major update (full card)"),
    (SiteUpdate.Significance.MINOR, "Minor update (compact row)"),
]


class FeedAnnouncementFormMixin(forms.ModelForm):
    """Add an opt-in 'Home feed' dropdown to any ModelAdmin or Inline form."""

    feed_announcement = forms.ChoiceField(
        label="Home feed",
        choices=FEED_ANNOUNCEMENT_CHOICES,
        required=False,
        help_text=(
            "Optional: publish or update an entry on the homepage feed. "
            "Leave unset for minor edits that shouldn't appear in the feed."
        ),
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        existing = SiteUpdate.for_source(self.instance)
        if existing and existing.is_published:
            self.fields["feed_announcement"].initial = existing.significance
        else:
            self.fields["feed_announcement"].initial = ""


class FeedAnnouncementAdminMixin:
    """
    ModelAdmin mixin that syncs a linked SiteUpdate when saving via Django Admin.

    Subclasses must implement `get_feed_payload(self, obj) -> dict` returning
    keyword arguments for `SiteUpdate.sync_from_source` (`category`, `title`,
    `summary`, `url`, `is_published`, and optionally `image_url`, `published_at`).
    """

    def get_feed_payload(self, obj) -> dict:
        raise NotImplementedError("Subclasses must implement get_feed_payload(obj).")

    def save_model(self, request, obj, form, change):
        super().save_model(request, obj, form, change)
        payload = self.get_feed_payload(obj)

        if "feed_announcement" in form.cleaned_data:
            significance = form.cleaned_data.get("feed_announcement", "")
            SiteUpdate.sync_from_source(obj, significance, **payload)
        else:
            # Handle changelist list_editable updates (e.g. unpublishing a post/project)
            existing = SiteUpdate.for_source(obj)
            if existing and not payload.get("is_published", True) and existing.is_published:
                existing.is_published = False
                existing.save(update_fields=["is_published", "updated_at"])
