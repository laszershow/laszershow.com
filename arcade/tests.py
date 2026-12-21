"""Tests for laszer//cade models, views, cabinet rendering, and admin feed opt-in."""
from django.contrib.admin.sites import AdminSite
from django.contrib.auth import get_user_model
from django.test import RequestFactory, TestCase
from django.urls import reverse

from arcade.admin import ArcadeGameAdmin
from arcade.models import ArcadeGame
from home.models import SiteUpdate
from laszershow.base_tests import BaseTemplateTests


class ArcadeLobbyTests(BaseTemplateTests):
    url_path = "/laszercade/"
    template_name = "arcade/arcade.html"

    def test_arcade_header_and_stylesheet_appear(self):
        soup = self.get_soup()
        header = soup.find("h1", class_="arcade-title")
        self.assertIsNotNone(header, "laszer//cade title missing")
        self.assertEqual(header.get_text(), "laszer//cade")

        arcade_css = soup.find("link", href=lambda h: h and "arcade.css" in h)
        self.assertIsNotNone(arcade_css, "arcade.css stylesheet should load on /laszercade/")

    def test_seeded_bug_zapper_cabinet_appears_in_lobby(self):
        response = self.client.get(reverse("arcade"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "bug zapper")
        self.assertContains(response, "/laszercade/bug-zapper/")
        self.assertContains(response, "1 CABINET ONLINE")


class ArcadeCabinetAndAdminTests(TestCase):
    def test_bug_zapper_cabinet_page_renders_playable_canvas_and_script(self):
        game = ArcadeGame.objects.get(slug="bug-zapper")
        response = self.client.get(game.get_absolute_url())
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "arcade/game_detail.html")
        self.assertContains(response, 'id="bug-zapper-canvas"')
        self.assertContains(response, "bug_zapper.js")
        self.assertContains(response, "arcade.css")
        self.assertContains(response, "back to laszer//cade")
        # Navbar link for laszer//cade stays active on cabinet detail pages
        self.assertContains(response, 'class="nav-link active" aria-current="page" href="/laszercade/"')

    def test_coming_soon_and_unpublished_cabinets(self):
        coming_soon = ArcadeGame.objects.create(
            title="Laser Pong",
            slug="laser-pong",
            tagline="Neon reflex paddle duel.",
            genre="Reflex",
            status=ArcadeGame.Status.COMING_SOON,
            is_published=True,
        )
        draft = ArcadeGame.objects.create(
            title="Secret Prototype",
            slug="secret-prototype",
            tagline="Not ready yet.",
            status=ArcadeGame.Status.BETA,
            is_published=False,
        )

        self.assertFalse(coming_soon.is_playable)
        self.assertEqual(str(coming_soon), "Laser Pong")

        lobby_resp = self.client.get(reverse("arcade"))
        self.assertContains(lobby_resp, "Laser Pong")
        self.assertNotContains(lobby_resp, "Secret Prototype")

        preview_resp = self.client.get(coming_soon.get_absolute_url())
        self.assertEqual(preview_resp.status_code, 200)
        self.assertContains(preview_resp, "UNDER CONSTRUCTION")

        draft_resp = self.client.get(draft.get_absolute_url())
        self.assertEqual(draft_resp.status_code, 404)

    def test_arcade_admin_can_opt_in_to_home_feed(self):
        SiteUpdate.objects.all().delete()
        site = AdminSite()
        game_admin = ArcadeGameAdmin(ArcadeGame, site)
        User = get_user_model()
        staff_user = User.objects.create_superuser(
            username="arcade_admin",
            email="arcade@example.com",
            password="password123",
        )
        request = RequestFactory().post("/admin/")
        request.user = staff_user

        game = ArcadeGame(
            title="Neon Snake",
            slug="neon-snake",
            tagline="Classic grid snake with laser trails.",
            genre="Classic",
            status=ArcadeGame.Status.PLAYABLE,
            is_published=True,
        )
        FormClass = game_admin.get_form(request)
        form = FormClass(
            data={
                "title": game.title,
                "slug": game.slug,
                "tagline": game.tagline,
                "genre": game.genre,
                "status": game.status,
                "description": "",
                "controls_hint": "Arrow keys or swipe",
                "cabinet_template": "",
                "script_path": "",
                "is_featured": False,
                "is_published": True,
                "display_order": 2,
                "feed_announcement": SiteUpdate.Significance.MAJOR,
            },
            instance=game,
        )
        self.assertTrue(form.is_valid(), form.errors)
        game_admin.save_model(request, form.instance, form, change=False)

        linked = SiteUpdate.for_source(form.instance)
        self.assertIsNotNone(linked)
        self.assertEqual(linked.category, SiteUpdate.Category.GAME)
        self.assertEqual(linked.significance, SiteUpdate.Significance.MAJOR)
        self.assertEqual(linked.url, "/laszercade/neon-snake/")
