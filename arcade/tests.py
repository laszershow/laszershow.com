"""Tests for laszer//cade models, views, daily cipher engines, leaderboards, and all 5 cabinets."""
from datetime import date
import json
import time

from django.contrib.admin.sites import AdminSite
from django.contrib.auth import get_user_model
from django.contrib.messages.storage.fallback import FallbackStorage
from django.core.cache import cache
from django.core.signing import TimestampSigner
from django.test import RequestFactory, TestCase
from django.urls import reverse

from arcade.admin import ArcadeGameAdmin, ArcadeScoreAdmin
from arcade.cipher_score import (
    VOWELS,
    get_daily_hints,
    get_daily_letter_values,
    is_valid_word,
    score_word,
)
from arcade.cipher_shift import (
    build_discovered_hierarchy,
    compute_row_shifts,
    get_shift_hints,
    get_shift_letter_values,
    get_word_ranking,
)
from arcade.models import (
    CALLSIGN_PATTERN,
    ArcadeGame,
    ArcadeScore,
)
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

    def test_all_five_seeded_cabinets_appear_newest_first_with_art_previews(self):
        response = self.client.get(reverse("arcade"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "5 CABINETS ONLINE")

        expected_order = [
            "cipher-shift",
            "packet-rush",
            "signal-lock",
            "cipher-score",
            "bug-zapper",
        ]
        self.assertEqual([g.slug for g in response.context["games"]], expected_order)

        html = response.content.decode("utf-8")
        positions = [html.index(f"/laszercade/{slug}/") for slug in expected_order]
        self.assertEqual(positions, sorted(positions))

        for slug in expected_order:
            self.assertContains(response, f"assets/arcade/{slug}.svg")
        self.assertContains(response, "CABINET // 05")
        self.assertContains(response, "CABINET // 01")


class ArcadeCabinetAndAdminTests(TestCase):
    def test_all_five_cabinet_pages_render_playable_widgets_and_leaderboard(self):
        expected = {
            "bug-zapper": ('id="bug-zapper-canvas"', "bug_zapper.js"),
            "cipher-score": ('id="cipher-score-app"', "cipher_score.js"),
            "cipher-shift": ('id="cipher-shift-app"', "cipher_shift.js"),
            "signal-lock": ('id="signal-lock-app"', "signal_lock.js"),
            "packet-rush": ('id="packet-rush-canvas"', "packet_rush.js"),
        }
        for slug, (marker, script_name) in expected.items():
            game = ArcadeGame.objects.get(slug=slug)
            response = self.client.get(game.get_absolute_url())
            self.assertEqual(response.status_code, 200)
            self.assertTemplateUsed(response, "arcade/game_detail.html")
            self.assertContains(response, marker)
            self.assertContains(response, script_name)
            self.assertContains(response, "leaderboard.js")
            self.assertContains(response, 'id="arcade-leaderboard"')
            self.assertContains(response, "arcade.css")
            self.assertContains(response, "back to laszer//cade")
            self.assertContains(
                response,
                'class="nav-link active" aria-current="page" href="/laszercade/"',
            )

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
                "display_order": 5,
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


class CipherScoreEngineAndApiTests(TestCase):
    def test_three_separate_daily_ciphers_and_hints(self):
        day = date(2026, 12, 21)
        easy_vals = get_daily_letter_values(day, "easy")
        normal_vals = get_daily_letter_values(day, "normal")
        hard_vals = get_daily_letter_values(day, "hard")

        self.assertEqual(sorted(easy_vals.values()), list(range(1, 27)))
        self.assertEqual(sorted(normal_vals.values()), list(range(1, 27)))
        # All 3 difficulties have distinct daily ciphers
        self.assertNotEqual(easy_vals, normal_vals)
        self.assertNotEqual(easy_vals, hard_vals)
        self.assertNotEqual(normal_vals, hard_vals)

        # Hard mode has negative trap letters and +25 jackpot
        self.assertEqual(min(hard_vals.values()), -10)
        self.assertEqual(max(hard_vals.values()), 25)
        self.assertEqual(len([v for v in hard_vals.values() if v < 0]), 6)

        # Easy reveals 1 vowel + 1 consonant; normal & hard reveal none
        easy_hints = get_daily_hints(day, "easy")
        self.assertEqual(len(easy_hints), 2)
        self.assertEqual(sum(1 for k in easy_hints if k in VOWELS), 1)
        self.assertEqual(get_daily_hints(day, "normal"), {})
        self.assertEqual(get_daily_hints(day, "hard"), {})

        self.assertTrue(is_valid_word("SASSY"))
        self.assertTrue(is_valid_word("GAMES"))
        self.assertFalse(is_valid_word("ZZZZZ"))

    def test_daily_metadata_endpoint_has_five_attempts_and_no_table_leak(self):
        easy_resp = self.client.get(reverse("cipher_score_daily") + "?difficulty=easy")
        self.assertEqual(easy_resp.status_code, 200)
        easy_data = easy_resp.json()
        self.assertEqual(easy_data["max_attempts"], 5)
        self.assertEqual(len(easy_data["hints"]), 2)
        self.assertNotIn("letter_values", easy_data)
        self.assertNotIn("reveal", easy_data)

        normal_resp = self.client.get(reverse("cipher_score_daily") + "?difficulty=normal")
        self.assertEqual(normal_resp.status_code, 200)
        self.assertEqual(normal_resp.json()["hints"], {})

    def test_submit_five_guesses_hides_values_until_fifth_then_records_leaderboard(self):
        submit_url = reverse("cipher_score_submit")

        # Try 1 & 4: still incomplete, no reveal
        resp1 = self.client.post(
            submit_url,
            data=json.dumps({"difficulty": "normal", "guesses": ["SASSY"]}),
            content_type="application/json",
        )
        self.assertEqual(resp1.status_code, 200)
        data1 = resp1.json()
        self.assertFalse(data1["completed"])
        self.assertEqual(data1["attempts_left"], 4)
        self.assertNotIn("reveal", data1)

        # Try 5: completes puzzle, reveals A-Z values, and records score with fake callsign
        five_words = ["SASSY", "CRANE", "GAMES", "LASER", "PIXEL"]
        resp5 = self.client.post(
            submit_url,
            data=json.dumps({"difficulty": "normal", "guesses": five_words}),
            content_type="application/json",
        )
        self.assertEqual(resp5.status_code, 200)
        data5 = resp5.json()
        self.assertTrue(data5["completed"])
        self.assertEqual(data5["attempts_left"], 0)
        self.assertEqual(
            data5["total_score"],
            sum(r["score"] for r in data5["results"]),
        )
        self.assertIn("reveal", data5)
        letter_values = data5["reveal"]["letter_values"]
        self.assertEqual(len(letter_values), 26)
        self.assertEqual(
            data5["results"][0]["score"],
            score_word("SASSY", letter_values),
        )
        self.assertEqual(len(data5["reveal"]["best_word"]["word"]), 5)

        # Guest receives a valid retro callsign and appears on today's normal leaderboard
        self.assertRegex(data5["player_name"], CALLSIGN_PATTERN)
        self.assertEqual(len(data5["leaderboard"]), 1)
        self.assertEqual(data5["leaderboard"][0]["player_name"], data5["player_name"])
        self.assertEqual(data5["leaderboard"][0]["score"], data5["total_score"])

    def test_submit_rejects_repeat_words_invalid_words_and_sixth_guess(self):
        submit_url = reverse("cipher_score_submit")

        dup_resp = self.client.post(
            submit_url,
            data=json.dumps({"difficulty": "normal", "guesses": ["APPLE", "apple"]}),
            content_type="application/json",
        )
        self.assertEqual(dup_resp.status_code, 400)

        invalid_resp = self.client.post(
            submit_url,
            data=json.dumps({"difficulty": "normal", "guesses": ["ZZZZZ"]}),
            content_type="application/json",
        )
        self.assertEqual(invalid_resp.status_code, 400)

        too_many_resp = self.client.post(
            submit_url,
            data=json.dumps(
                {
                    "difficulty": "normal",
                    "guesses": ["APPLE", "CRANE", "GAMES", "LASER", "PIXEL", "SCORE"],
                }
            ),
            content_type="application/json",
        )
        self.assertEqual(too_many_resp.status_code, 400)


class ArcadeLeaderboardTests(TestCase):
    def setUp(self):
        cache.clear()
        self.signer = TimestampSigner(salt="laszercade.play_token.v1")

    def _make_token(self, slug: str, mode: str = "default", age_seconds: float = 10.0) -> str:
        issued_at = f"{time.time() - age_seconds:.3f}"
        return self.signer.sign(f"{slug}:{mode}:{issued_at}")

    def test_guest_scores_get_fake_callsigns_and_reject_arbitrary_names(self):
        url = reverse("arcade_leaderboard", kwargs={"slug": "bug-zapper"})

        # Guest trying to inject an arbitrary custom name gets a server-generated callsign instead
        resp1 = self.client.post(
            url,
            data=json.dumps({
                "score": 250,
                "player_name": "evil@email.com",
                "play_token": self._make_token("bug-zapper"),
            }),
            content_type="application/json",
        )
        self.assertEqual(resp1.status_code, 201)
        data1 = resp1.json()
        self.assertRegex(data1["player_name"], CALLSIGN_PATTERN)
        self.assertNotEqual(data1["player_name"], "evil@email.com")

        # Guest passing back their valid callsign keeps it
        valid_callsign = data1["player_name"]
        resp2 = self.client.post(
            url,
            data=json.dumps({
                "score": 410,
                "player_name": valid_callsign,
                "play_token": self._make_token("bug-zapper"),
            }),
            content_type="application/json",
        )
        self.assertEqual(resp2.status_code, 201)
        data2 = resp2.json()
        self.assertEqual(data2["player_name"], valid_callsign)
        self.assertEqual(data2["entries"][0]["score"], 410)
        self.assertEqual(data2["entries"][1]["score"], 250)

        # Direct POST to cipher-score & cipher-shift leaderboards is blocked (server-side verified only)
        for slug in ("cipher-score", "cipher-shift"):
            cs_url = reverse("arcade_leaderboard", kwargs={"slug": slug})
            spoof_resp = self.client.post(
                cs_url,
                data=json.dumps({"score": 9999, "mode": "normal"}),
                content_type="application/json",
            )
            self.assertEqual(spoof_resp.status_code, 400)

    def test_signed_in_user_uses_registered_username(self):
        User = get_user_model()
        user = User.objects.create_user(username="laszlo", password="password123")
        self.client.force_login(user)

        url = reverse("arcade_leaderboard", kwargs={"slug": "packet-rush"})
        resp = self.client.post(
            url,
            data=json.dumps({
                "score": 525,
                "play_token": self._make_token("packet-rush"),
            }),
            content_type="application/json",
        )
        self.assertEqual(resp.status_code, 201)
        data = resp.json()
        self.assertEqual(data["player_name"], "laszlo")
        self.assertTrue(data["entries"][0]["is_registered"])

        get_resp = self.client.get(url)
        self.assertEqual(get_resp.status_code, 200)
        self.assertEqual(get_resp.json()["entries"][0]["player_name"], "laszlo")
        self.assertEqual(ArcadeScore.objects.filter(user=user).count(), 1)

    def test_play_token_validation_bounds_and_duplicate_dedupe(self):
        token_url = reverse("arcade_play_token", kwargs={"slug": "signal-lock"})
        token_resp = self.client.post(
            token_url,
            data=json.dumps({"mode": "endless"}),
            content_type="application/json",
        )
        self.assertEqual(token_resp.status_code, 200)
        fresh_token = token_resp.json()["token"]

        # Play token endpoint rejects server-scored games
        cs_token_resp = self.client.post(
            reverse("arcade_play_token", kwargs={"slug": "cipher-score"}),
            content_type="application/json",
        )
        self.assertEqual(cs_token_resp.status_code, 400)

        lb_url = reverse("arcade_leaderboard", kwargs={"slug": "signal-lock"})

        # Missing token rejected
        missing_resp = self.client.post(
            lb_url,
            data=json.dumps({"score": 5, "mode": "endless"}),
            content_type="application/json",
        )
        self.assertEqual(missing_resp.status_code, 400)

        # Too-fast token rejected
        fast_resp = self.client.post(
            lb_url,
            data=json.dumps({"score": 5, "mode": "endless", "play_token": fresh_token}),
            content_type="application/json",
        )
        self.assertEqual(fast_resp.status_code, 400)

        # Out-of-bounds score for signal-lock (> 200) rejected
        bounds_resp = self.client.post(
            lb_url,
            data=json.dumps({
                "score": 999,
                "mode": "endless",
                "play_token": self._make_token("signal-lock", "endless"),
            }),
            content_type="application/json",
        )
        self.assertEqual(bounds_resp.status_code, 400)

        # Duplicate consecutive burst within 15s is deduplicated
        valid_resp = self.client.post(
            lb_url,
            data=json.dumps({
                "score": 12,
                "mode": "endless",
                "play_token": self._make_token("signal-lock", "endless"),
            }),
            content_type="application/json",
        )
        self.assertEqual(valid_resp.status_code, 201)
        callsign = valid_resp.json()["player_name"]

        dup_resp = self.client.post(
            lb_url,
            data=json.dumps({
                "score": 12,
                "mode": "endless",
                "player_name": callsign,
                "play_token": self._make_token("signal-lock", "endless"),
            }),
            content_type="application/json",
        )
        self.assertEqual(dup_resp.status_code, 200)
        self.assertTrue(dup_resp.json()["duplicate"])
        self.assertFalse(dup_resp.json()["recorded"])
        self.assertEqual(ArcadeScore.objects.filter(player_name=callsign, score=12).count(), 1)

    def test_leaderboard_rate_limit_returns_429(self):
        lb_url = reverse("arcade_leaderboard", kwargs={"slug": "bug-zapper"})
        statuses = []
        for _ in range(21):
            resp = self.client.post(
                lb_url,
                data=json.dumps({"score": 10}),
                content_type="application/json",
            )
            statuses.append(resp.status_code)
        self.assertEqual(statuses[-1], 429)

    def test_admin_moderation_actions(self):
        game = ArcadeGame.objects.get(slug="bug-zapper")
        s1 = ArcadeScore.objects.create(game=game, mode="default", player_name="NEON-FOX-11", score=150)
        ArcadeScore.objects.create(game=game, mode="default", player_name="NEON-FOX-11", score=250)
        s3 = ArcadeScore.objects.create(game=game, mode="default", player_name="CYBER-OWL-22", score=50_000)
        ArcadeScore.objects.create(game=game, mode="default", player_name="CYBER-OWL-22", score=300)

        score_admin = ArcadeScoreAdmin(ArcadeScore, AdminSite())
        request = RequestFactory().post("/admin/")
        request.session = "session"
        request._messages = FallbackStorage(request)

        # Delete high scores above 10,000
        score_admin.delete_high_scores(request, ArcadeScore.objects.filter(pk=s3.pk))
        self.assertFalse(ArcadeScore.objects.filter(pk=s3.pk).exists())
        self.assertEqual(ArcadeScore.objects.count(), 3)

        # Delete all scores from selected callsign
        score_admin.delete_by_callsign(request, ArcadeScore.objects.filter(pk=s1.pk))
        self.assertEqual(ArcadeScore.objects.filter(player_name="NEON-FOX-11").count(), 0)
        self.assertEqual(ArcadeScore.objects.count(), 1)

    def test_admin_set_as_featured_on_home_action_is_exclusive(self):
        game_admin = ArcadeGameAdmin(ArcadeGame, AdminSite())
        request = RequestFactory().post("/admin/")
        request.session = "session"
        request._messages = FallbackStorage(request)

        target = ArcadeGame.objects.get(slug="packet-rush")
        game_admin.set_as_featured_on_home(request, ArcadeGame.objects.filter(pk=target.pk))

        featured_slugs = list(ArcadeGame.objects.filter(is_featured=True).values_list("slug", flat=True))
        self.assertEqual(featured_slugs, ["packet-rush"])


class CipherShiftEngineAndApiTests(TestCase):
    def test_separate_daily_ciphers_all_1_to_26_and_rebalanced_hints(self):
        day = date(2026, 12, 22)
        shift_easy = get_shift_letter_values(day, "easy")
        shift_normal = get_shift_letter_values(day, "normal")
        shift_hard = get_shift_letter_values(day, "hard")
        score_normal = get_daily_letter_values(day, "normal")

        # All 3 difficulties now use 1..26 with zero negative values
        self.assertEqual(sorted(shift_easy.values()), list(range(1, 27)))
        self.assertEqual(sorted(shift_normal.values()), list(range(1, 27)))
        self.assertEqual(sorted(shift_hard.values()), list(range(1, 27)))
        self.assertNotEqual(shift_easy, shift_normal)
        self.assertNotEqual(shift_normal, shift_hard)
        self.assertNotEqual(shift_normal, score_normal)

        # Hints: Easy = 4 (2 vowels + 2 consonants), Normal = 2 (1+1), Hard = 0
        easy_hints = get_shift_hints(day, "easy")
        self.assertEqual(len(easy_hints), 4)
        self.assertEqual(sum(1 for k in easy_hints if k in VOWELS), 2)

        normal_hints = get_shift_hints(day, "normal")
        self.assertEqual(len(normal_hints), 2)
        self.assertEqual(sum(1 for k in normal_hints if k in VOWELS), 1)

        self.assertEqual(get_shift_hints(day, "hard"), {})

    def test_compute_row_shifts_compares_column_wise_against_previous_word(self):
        values = {"A": 5, "B": 10, "C": 15, "D": 20, "E": 25}
        self.assertEqual(
            compute_row_shifts("ABCDE", None, values),
            ["neutral", "neutral", "neutral", "neutral", "neutral"],
        )
        self.assertEqual(
            compute_row_shifts("CBAED", "ABCDE", values),
            ["up", "neutral", "down", "up", "down"],
        )

    def test_discovered_hierarchy_merges_chains_and_keeps_disjoint_pairs(self):
        results = [
            {"word": "AAAAA", "shifts": ["neutral"] * 5},
            {"word": "QAAUA", "shifts": ["up", "neutral", "neutral", "down", "neutral"]},
            {"word": "SAAUA", "shifts": ["up", "neutral", "neutral", "neutral", "neutral"]},
        ]
        chains = build_discovered_hierarchy(results)
        self.assertIn("S > Q > A > U", chains)

        disjoint = [
            {"word": "AXUXX", "shifts": ["neutral"] * 5},
            {"word": "QXTXX", "shifts": ["up", "neutral", "up", "neutral", "neutral"]},
        ]
        disjoint_chains = build_discovered_hierarchy(disjoint)
        self.assertEqual(sorted(disjoint_chains), ["Q > A", "T > U"])

    def test_word_ranking_returns_exact_rank_and_percentile(self):
        day = date(2026, 12, 22)
        best = get_word_ranking(1000, day, "normal")
        self.assertEqual(best["rank"], 1)
        self.assertEqual(best["percentile"], 100.0)
        self.assertGreater(best["total_words"], 10000)

        low = get_word_ranking(5, day, "normal")
        self.assertEqual(low["rank"], low["total_words"] + 1)

    def test_daily_metadata_endpoint_hides_values_and_matches_hint_counts(self):
        easy_resp = self.client.get(reverse("cipher_shift_daily") + "?difficulty=easy")
        self.assertEqual(easy_resp.status_code, 200)
        easy_data = easy_resp.json()
        self.assertEqual(easy_data["max_attempts"], 5)
        self.assertEqual(len(easy_data["hints"]), 4)
        self.assertTrue(easy_data["show_hierarchy"])
        self.assertNotIn("letter_values", easy_data)
        self.assertNotIn("reveal", easy_data)

        normal_resp = self.client.get(reverse("cipher_shift_daily") + "?difficulty=normal")
        self.assertEqual(normal_resp.status_code, 200)
        normal_data = normal_resp.json()
        self.assertEqual(len(normal_data["hints"]), 2)
        self.assertTrue(normal_data["show_hierarchy"])

        hard_resp = self.client.get(reverse("cipher_shift_daily") + "?difficulty=hard")
        self.assertEqual(hard_resp.status_code, 200)
        hard_data = hard_resp.json()
        self.assertEqual(hard_data["hints"], {})
        self.assertTrue(hard_data["show_hierarchy"])

    def test_cabinet_places_input_above_board_with_expandable_instructions(self):
        resp = self.client.get(reverse("arcade_game", kwargs={"slug": "cipher-shift"}))
        self.assertEqual(resp.status_code, 200)
        html = resp.content.decode("utf-8")
        # Input form sits below the results board so latest guesses stack upward above the keyboard
        self.assertLess(html.index('id="csh-board"'), html.index('id="csh-form"'))
        self.assertIn("csh-details", html)
        self.assertIn('id="csh-hierarchy-bar"', html)
        self.assertIn('id="csh-sort-btn"', html)

    def test_submit_tracks_column_shifts_and_records_only_peak_word_score(self):
        submit_url = reverse("cipher_shift_submit")

        # Try 1: neutral row, no reveal
        resp1 = self.client.post(
            submit_url,
            data=json.dumps({"difficulty": "normal", "guesses": ["CRANE"]}),
            content_type="application/json",
        )
        self.assertEqual(resp1.status_code, 200)
        data1 = resp1.json()
        self.assertFalse(data1["completed"])
        self.assertNotIn("reveal", data1)
        self.assertEqual(
            data1["results"][0]["shifts"],
            ["neutral", "neutral", "neutral", "neutral", "neutral"],
        )
        self.assertTrue(data1["results"][0]["is_peak"])
        self.assertEqual(data1["peak_score"], data1["results"][0]["score"])

        # Try 5: completes puzzle, verifies column shifts & peak-word leaderboard score
        five_words = ["CRANE", "GAMES", "LASER", "PIXEL", "SASSY"]
        resp5 = self.client.post(
            submit_url,
            data=json.dumps({"difficulty": "normal", "guesses": five_words}),
            content_type="application/json",
        )
        self.assertEqual(resp5.status_code, 200)
        data5 = resp5.json()
        self.assertTrue(data5["completed"])
        self.assertIn("reveal", data5)

        letter_values = data5["reveal"]["letter_values"]
        expected_scores = [score_word(w, letter_values) for w in five_words]
        expected_peak = max(expected_scores)

        self.assertEqual(data5["peak_score"], expected_peak)
        self.assertNotEqual(data5["peak_score"], sum(expected_scores))
        self.assertEqual(
            data5["results"][1]["shifts"],
            compute_row_shifts(five_words[1], five_words[0], letter_values),
        )
        for row in data5["results"]:
            self.assertEqual(row["is_peak"], row["score"] == expected_peak)

        # Leaderboard records peak_score (not sum)
        self.assertRegex(data5["player_name"], CALLSIGN_PATTERN)
        self.assertEqual(len(data5["leaderboard"]), 1)
        self.assertEqual(data5["leaderboard"][0]["score"], expected_peak)

    def test_submit_rejects_duplicates_invalid_words_and_sixth_guess(self):
        submit_url = reverse("cipher_shift_submit")

        dup_resp = self.client.post(
            submit_url,
            data=json.dumps({"difficulty": "normal", "guesses": ["LASER", "laser"]}),
            content_type="application/json",
        )
        self.assertEqual(dup_resp.status_code, 400)

        invalid_resp = self.client.post(
            submit_url,
            data=json.dumps({"difficulty": "normal", "guesses": ["QQQQQ"]}),
            content_type="application/json",
        )
        self.assertEqual(invalid_resp.status_code, 400)

        too_many_resp = self.client.post(
            submit_url,
            data=json.dumps(
                {
                    "difficulty": "normal",
                    "guesses": ["APPLE", "CRANE", "GAMES", "LASER", "PIXEL", "SCORE"],
                }
            ),
            content_type="application/json",
        )
        self.assertEqual(too_many_resp.status_code, 400)

    def test_daily_puzzle_date_rolls_over_at_midnight_pacific(self):
        from datetime import datetime, timezone as dt_timezone
        from unittest.mock import patch

        from arcade.cipher_score import get_puzzle_date

        # Winter (PST = UTC-8): 2026-12-25 07:59:59 UTC is still Dec 24 23:59:59 PST
        before_pst = datetime(2026, 12, 25, 7, 59, 59, tzinfo=dt_timezone.utc)
        at_pst = datetime(2026, 12, 25, 8, 0, 0, tzinfo=dt_timezone.utc)
        with patch("arcade.cipher_score.timezone.now", return_value=before_pst):
            self.assertEqual(get_puzzle_date(), date(2026, 12, 24))
        with patch("arcade.cipher_score.timezone.now", return_value=at_pst):
            self.assertEqual(get_puzzle_date(), date(2026, 12, 25))

        # Summer (PDT = UTC-7): 2026-07-10 06:59:59 UTC is still Jul 9 23:59:59 PDT
        before_pdt = datetime(2026, 7, 10, 6, 59, 59, tzinfo=dt_timezone.utc)
        at_pdt = datetime(2026, 7, 10, 7, 0, 0, tzinfo=dt_timezone.utc)
        with patch("arcade.cipher_score.timezone.now", return_value=before_pdt):
            self.assertEqual(get_puzzle_date(), date(2026, 7, 9))
        with patch("arcade.cipher_score.timezone.now", return_value=at_pdt):
            self.assertEqual(get_puzzle_date(), date(2026, 7, 10))

    def test_manual_seed_revision_rotates_cipher_shift_values_and_management_command(self):
        from django.core.management import call_command

        from arcade.cipher_shift import get_shift_letter_values

        game = ArcadeGame.objects.get(slug="cipher-shift")
        # Data migration 0008 already bumped cipher-shift from 0 -> 1
        self.assertGreaterEqual(game.daily_seed_revision, 1)

        day = date(2026, 12, 24)
        rev0 = get_shift_letter_values(day, "normal", seed_revision=0)
        rev1 = get_shift_letter_values(day, "normal", seed_revision=1)
        self.assertNotEqual(rev0, rev1)

        # Management command bumps revision further and changes API metadata seed_revision
        before_rev = game.daily_seed_revision
        call_command("refresh_daily_puzzles", "cipher-shift")
        game.refresh_from_db()
        self.assertEqual(game.daily_seed_revision, before_rev + 1)

        meta_resp = self.client.get(reverse("cipher_shift_daily") + "?difficulty=normal")
        self.assertEqual(meta_resp.status_code, 200)
        self.assertEqual(meta_resp.json()["seed_revision"], before_rev + 1)

        # Full-width share button rendered in both Cipher Shift and Cipher Score templates
        for slug in ("cipher-shift", "cipher-score"):
            resp = self.client.get(reverse("arcade_game", kwargs={"slug": slug}))
            self.assertEqual(resp.status_code, 200)
            self.assertContains(resp, "cs-share-cta")
            self.assertContains(resp, "share results")

        # Cipher Shift hides empty word rows until words are submitted
        shift_resp = self.client.get(reverse("arcade_game", kwargs={"slug": "cipher-shift"}))
        self.assertContains(shift_resp, 'id="csh-board" class="cs-board is-hidden"')
        self.assertContains(shift_resp, 'class="cs-row is-hidden"')

    def test_leaderboard_read_cache_serves_and_invalidates_on_new_score(self):
        from django.core.cache import cache
        from django.test import override_settings

        cache.clear()
        url = reverse("arcade_leaderboard", kwargs={"slug": "bug-zapper"})
        with override_settings(HOT_READ_CACHE_TTL=30):
            first = self.client.get(url)
            self.assertEqual(first.status_code, 200)
            self.assertEqual(first.json()["entries"], [])

            # Submit a valid score via play token; leaderboard cache should invalidate immediately
            token = self.client.post(
                reverse("arcade_play_token", kwargs={"slug": "bug-zapper"}),
                data=json.dumps({"mode": "default"}),
                content_type="application/json",
            ).json()["token"]
            from arcade.views import _token_signer
            old_token = _token_signer.sign("bug-zapper:default:1000.000")
            post_resp = self.client.post(
                url,
                data=json.dumps({"play_token": old_token, "score": 420, "player_name": "CacheAce"}),
                content_type="application/json",
            )
            self.assertIn(post_resp.status_code, (200, 201))
            self.assertTrue(token)

            refreshed = self.client.get(url)
            self.assertEqual(refreshed.status_code, 200)
            self.assertEqual(
                refreshed["Cache-Control"],
                "public, max-age=30, s-maxage=60, stale-while-revalidate=120",
            )
            entries = refreshed.json()["entries"]
            self.assertEqual(len(entries), 1)
            self.assertEqual(entries[0]["score"], 420)

        for daily_url in (reverse("cipher_shift_daily"), reverse("cipher_score_daily")):
            daily_resp = self.client.get(daily_url)
            self.assertEqual(daily_resp.status_code, 200)
            self.assertIn("s-maxage=60", daily_resp["Cache-Control"])
            self.assertIn("stale-while-revalidate=120", daily_resp["Cache-Control"])

    def test_cipher_shift_archive_dates_and_leaderboard_isolation(self):
        from datetime import timedelta
        from arcade.cipher_score import get_puzzle_date

        today = get_puzzle_date()
        archive_day = date(2026, 12, 22)

        # Valid archive date returns deterministic metadata with is_archive=True
        arch_resp = self.client.get(
            reverse("cipher_shift_daily") + f"?difficulty=normal&date={archive_day.isoformat()}"
        )
        self.assertEqual(arch_resp.status_code, 200)
        arch_data = arch_resp.json()
        self.assertEqual(arch_data["date"], archive_day.isoformat())
        self.assertEqual(arch_data["puzzle_number"], 1)
        self.assertTrue(arch_data["is_archive"])
        self.assertEqual(arch_data["min_date"], "2026-12-22")

        # Future date is rejected with 400
        tomorrow = (today + timedelta(days=1)).isoformat()
        future_resp = self.client.get(reverse("cipher_shift_daily") + f"?date={tomorrow}")
        self.assertEqual(future_resp.status_code, 400)

        # Pre-epoch date is rejected with 400
        pre_epoch = self.client.get(reverse("cipher_shift_daily") + "?date=2026-12-01")
        self.assertEqual(pre_epoch.status_code, 400)

        # Submitting 5 words to an archive date records score on that archive date only
        submit_resp = self.client.post(
            reverse("cipher_shift_submit"),
            data=json.dumps({
                "difficulty": "normal",
                "date": archive_day.isoformat(),
                "guesses": ["CRANE", "GAMES", "LASER", "PIXEL", "SASSY"],
            }),
            content_type="application/json",
        )
        self.assertEqual(submit_resp.status_code, 200)
        sub_data = submit_resp.json()
        self.assertEqual(sub_data["date"], archive_day.isoformat())
        self.assertTrue(sub_data["completed"])
        self.assertEqual(
            ArcadeScore.objects.filter(
                game__slug="cipher-shift",
                mode="normal",
                puzzle_date=archive_day,
            ).count(),
            1,
        )
        self.assertEqual(
            ArcadeScore.objects.filter(
                game__slug="cipher-shift",
                mode="normal",
                puzzle_date=today,
            ).count(),
            0,
        )

    def test_lobby_displays_live_champions_and_genre_filters(self):
        # Initially empty boards show NO CHAMPION YET
        empty_resp = self.client.get(reverse("arcade"))
        self.assertEqual(empty_resp.status_code, 200)
        self.assertContains(empty_resp, "NO CHAMPION YET")
        self.assertContains(empty_resp, "filter by genre:")

        # Seed a Bug Zapper champion and verify lobby surfaces #1
        bz = ArcadeGame.objects.get(slug="bug-zapper")
        ArcadeScore.objects.create(game=bz, mode="default", player_name="LASER-OWL-77", score=999)
        ArcadeScore.objects.create(game=bz, mode="default", player_name="RUNNER-UP-11", score=500)

        champ_resp = self.client.get(reverse("arcade"))
        self.assertEqual(champ_resp.status_code, 200)
        self.assertContains(champ_resp, "LASER-OWL-77")
        self.assertContains(champ_resp, "999 PTS")
        self.assertNotContains(champ_resp, "RUNNER-UP-11")

        # Genre filter narrows displayed cabinets
        filtered = self.client.get(reverse("arcade") + f"?genre={bz.genre.lower()}")
        self.assertEqual(filtered.status_code, 200)
        self.assertContains(filtered, bz.title)

    def test_callsign_reroll_endpoint_and_lobby_player_card(self):
        from arcade.models import CALLSIGN_PATTERN

        resp = self.client.post(reverse("arcade_reroll_callsign"))
        self.assertEqual(resp.status_code, 200)
        callsign = resp.json()["callsign"]
        self.assertRegex(callsign, CALLSIGN_PATTERN)

        lobby = self.client.get(reverse("arcade"))
        self.assertContains(lobby, 'id="arcade-player-card"')
        self.assertContains(lobby, 'id="lobby-reroll-btn"')

        cabinet = self.client.get(reverse("arcade_game", kwargs={"slug": "bug-zapper"}))
        self.assertContains(cabinet, 'id="lb-reroll-btn"')
        self.assertContains(cabinet, "arcade_audio.js")
        self.assertContains(cabinet, "arcade-mute-btn")

        home_resp = self.client.get(reverse("home"))
        self.assertContains(home_resp, "arcade_audio.js")
        self.assertContains(home_resp, "arcade-mute-btn")


class PreviousPuzzlesArchiveTests(TestCase):
    """Verify #144: Previous Puzzles archive page and locked Live-Day Champions."""

    def test_archive_page_lists_locked_live_champion_and_ignores_higher_archive_replay(self):
        from datetime import timedelta
        from arcade.cipher_score import get_puzzle_date

        game = ArcadeGame.objects.get(slug="cipher-shift")
        yesterday = get_puzzle_date() - timedelta(days=1)

        # Live-day score recorded during the live Pacific day
        ArcadeScore.objects.create(
            game=game,
            mode="normal",
            puzzle_date=yesterday,
            player_name="LIVE-CHAMP",
            score=72,
            is_archive_run=False,
        )
        # Higher score recorded later as an archive replay must NOT displace LIVE-CHAMP
        ArcadeScore.objects.create(
            game=game,
            mode="normal",
            puzzle_date=yesterday,
            player_name="LATE-REPLAY",
            score=120,
            is_archive_run=True,
        )

        champ = ArcadeScore.live_day_champion(game, mode="normal", puzzle_date=yesterday)
        self.assertIsNotNone(champ)
        self.assertEqual(champ.player_name, "LIVE-CHAMP")
        self.assertEqual(champ.score, 72)

        resp = self.client.get(reverse("arcade_archive", kwargs={"slug": "cipher-shift"}))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "LIVE-CHAMP")
        self.assertContains(resp, "72 pts")
        self.assertNotContains(resp, "LATE-REPLAY")
        self.assertContains(resp, f"?date={yesterday.isoformat()}")

    def test_archive_submission_marks_is_archive_run_true(self):
        from datetime import timedelta
        from arcade.cipher_score import get_puzzle_date

        yesterday = get_puzzle_date() - timedelta(days=1)
        resp = self.client.post(
            reverse("cipher_shift_submit"),
            data=json.dumps({
                "difficulty": "normal",
                "date": yesterday.isoformat(),
                "guesses": ["CRANE", "GAMES", "LASER", "PIXEL", "SASSY"],
            }),
            content_type="application/json",
            HTTP_USER_AGENT="Mozilla/5.0",
        )
        self.assertEqual(resp.status_code, 200)
        player_name = resp.json()["player_name"]
        saved = ArcadeScore.objects.filter(
            game__slug="cipher-shift",
            mode="normal",
            puzzle_date=yesterday,
            player_name=player_name,
        ).first()
        self.assertIsNotNone(saved)
        self.assertTrue(saved.is_archive_run)

    def test_non_daily_cabinet_archive_returns_404(self):
        resp = self.client.get(reverse("arcade_archive", kwargs={"slug": "bug-zapper"}))
        self.assertEqual(resp.status_code, 404)
