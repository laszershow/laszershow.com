"""Django admin configuration for laszer//cade."""
from django.contrib import admin
from arcade.models import ArcadeGame, ArcadeScore
from home.feed_admin import FeedAnnouncementAdminMixin, FeedAnnouncementFormMixin
from home.models import SiteUpdate


class ArcadeGameAdminForm(FeedAnnouncementFormMixin):
    class Meta:
        model = ArcadeGame
        fields = "__all__"


@admin.register(ArcadeGame)
class ArcadeGameAdmin(FeedAnnouncementAdminMixin, admin.ModelAdmin):
    form = ArcadeGameAdminForm
    list_display = (
        "title",
        "genre",
        "status",
        "is_featured",
        "is_published",
        "display_order",
        "updated_at",
    )
    list_editable = ("status", "is_featured", "is_published", "display_order")
    list_filter = ("status", "genre", "is_featured", "is_published")
    search_fields = ("title", "tagline", "description", "genre")
    prepopulated_fields = {"slug": ("title",)}
    fieldsets = (
        (None, {"fields": ("title", "slug", "tagline", "genre", "status")}),
        ("Cabinet Details", {"fields": ("description", "controls_hint")}),
        ("Game Assets", {"fields": ("cabinet_template", "script_path")}),
        ("Display", {"fields": ("is_featured", "is_published", "display_order")}),
        ("Home Feed", {"fields": ("feed_announcement",)}),
    )

    def get_feed_payload(self, obj) -> dict:
        return {
            "category": SiteUpdate.Category.GAME,
            "title": f"new in laszer//cade: {obj.title}",
            "summary": obj.tagline,
            "url": obj.get_absolute_url(),
            "is_published": obj.is_published,
        }


@admin.register(ArcadeScore)
class ArcadeScoreAdmin(admin.ModelAdmin):
    list_display = ("game", "mode", "puzzle_date", "player_name", "score", "user", "created_at")
    list_filter = ("game", "mode", "puzzle_date")
    search_fields = ("player_name", "game__title")
    date_hierarchy = "created_at"
    readonly_fields = ("created_at",)
    actions = ("delete_by_callsign", "delete_high_scores")

    @admin.action(description="Delete all scores from selected callsigns")
    def delete_by_callsign(self, request, queryset):
        callsigns = list(queryset.values_list("player_name", flat=True).distinct())
        if callsigns:
            deleted, _ = ArcadeScore.objects.filter(player_name__in=callsigns).delete()
            self.message_user(request, f"Deleted {deleted} score(s) across {len(callsigns)} callsign(s).")

    @admin.action(description="Delete selected scores above 10,000")
    def delete_high_scores(self, request, queryset):
        deleted, _ = queryset.filter(score__gt=10_000).delete()
        self.message_user(request, f"Deleted {deleted} suspicious high score(s).")
