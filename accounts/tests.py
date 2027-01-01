"""Tests for lightweight user accounts, anti-spam signup, score claiming, and account deletion."""
from django.contrib.auth import get_user_model
from django.core import mail
from django.core.cache import cache
from django.test import TestCase
from django.urls import reverse

from accounts.models import UserProfile
from arcade.models import ArcadeGame, ArcadeScore

User = get_user_model()


class AccountsFlowTests(TestCase):
    def setUp(self):
        cache.clear()

    def test_signup_honeypot_reserved_names_and_rate_limit(self):
        signup_url = reverse("account_signup")

        # Honeypot filled -> rejected
        hp_resp = self.client.post(
            signup_url,
            data={
                "username": "validplayer",
                "email": "bot@example.com",
                "password1": "Str0ngPass!99",
                "password2": "Str0ngPass!99",
                "website": "https://spam.example.com",
            },
        )
        self.assertEqual(hp_resp.status_code, 200)
        self.assertFalse(User.objects.filter(username="validplayer").exists())

        # Reserved username -> rejected
        res_resp = self.client.post(
            signup_url,
            data={
                "username": "laszershow",
                "password1": "Str0ngPass!99",
                "password2": "Str0ngPass!99",
            },
        )
        self.assertEqual(res_resp.status_code, 200)
        self.assertContains(res_resp, "reserved")

        # Rate limit exceeded -> 429
        cache.set("accounts_signup_rate:" + "x", 5)
        for idx in range(5):
            r = self.client.post(
                signup_url,
                data={
                    "username": f"player_{idx}",
                    "password1": "Str0ngPass!99",
                    "password2": "Str0ngPass!99",
                },
                REMOTE_ADDR="203.0.113.55",
            )
            self.assertEqual(r.status_code, 302)
            self.client.post(reverse("account_logout"))

        throttled = self.client.post(
            signup_url,
            data={
                "username": "player_6",
                "password1": "Str0ngPass!99",
                "password2": "Str0ngPass!99",
            },
            REMOTE_ADDR="203.0.113.55",
        )
        self.assertEqual(throttled.status_code, 429)

    def test_signup_claims_guest_callsign_scores_without_stealing_owned_scores(self):
        game = ArcadeGame.objects.get(slug="bug-zapper")
        other_user = User.objects.create_user(username="other_owner", password="Str0ngPass!99")

        # Unclaimed guest score
        guest_score = ArcadeScore.objects.create(
            game=game,
            mode="default",
            player_name="NEON-77",
            score=420,
            user=None,
        )
        # Already-owned score with same callsign must NOT be stolen
        owned_score = ArcadeScore.objects.create(
            game=game,
            mode="default",
            player_name="NEON-77",
            score=999,
            user=other_user,
        )

        resp = self.client.post(
            reverse("account_signup"),
            data={
                "username": "laserfan",
                "email": "laserfan@example.com",
                "password1": "Str0ngPass!99",
                "password2": "Str0ngPass!99",
                "guest_callsign": "NEON-77",
                "claim_guest_scores": "on",
            },
            follow=True,
        )
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "@laserfan")
        self.assertContains(resp, "420")

        new_user = User.objects.get(username="laserfan")
        guest_score.refresh_from_db()
        owned_score.refresh_from_db()
        self.assertEqual(guest_score.user, new_user)
        self.assertEqual(guest_score.player_name, "laserfan")
        self.assertEqual(owned_score.user, other_user)

    def test_profile_settings_claim_password_reset_and_account_deletion(self):
        user = User.objects.create_user(
            username="qa_runner",
            email="qa_runner@example.com",
            password="OldPassword!99",
        )
        self.client.force_login(user)

        # Update bio via settings
        upd = self.client.post(
            reverse("account_settings"),
            data={"email": "qa_runner@example.com", "bio": "Breaking builds since 2015."},
            follow=True,
        )
        self.assertEqual(upd.status_code, 200)
        self.assertEqual(UserProfile.for_user(user).bio, "Breaking builds since 2015.")

        # Public profile displays bio
        prof = self.client.get(reverse("user_profile", kwargs={"username": "qa_runner"}))
        self.assertEqual(prof.status_code, 200)
        self.assertContains(prof, "Breaking builds since 2015.")
        self.assertContains(prof, "account settings")

        # GET /accounts/settings/ redirects to unified player hub #settings
        settings_get = self.client.get(reverse("account_settings"))
        self.assertEqual(settings_get.status_code, 302)
        self.assertIn("/u/qa_runner/#settings", settings_get["Location"])

        # Password reset sends email
        self.client.post(reverse("account_logout"))
        reset_resp = self.client.post(
            reverse("password_reset"),
            data={"email": "qa_runner@example.com"},
        )
        self.assertEqual(reset_resp.status_code, 302)
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, ["qa_runner@example.com"])
        self.assertIn("noreply@laszershow.com", mail.outbox[0].body)
        self.assertIn("support@laszershow.com", mail.outbox[0].body)
        self.assertTrue(mail.outbox[0].alternatives)
        html_body, mime_type = mail.outbox[0].alternatives[0]
        self.assertEqual(mime_type, "text/html")
        self.assertIn("laszershow-signature-banner.png", html_body)
        self.assertIn("support@laszershow.com", html_body)

        # Self-service account deletion requires DELETE + correct password
        self.client.force_login(user)
        bad_del = self.client.post(
            reverse("account_delete"),
            data={"confirm_text": "nope", "password": "OldPassword!99"},
        )
        self.assertEqual(bad_del.status_code, 400)
        self.assertTrue(User.objects.filter(pk=user.pk).exists())

        ok_del = self.client.post(
            reverse("account_delete"),
            data={"confirm_text": "DELETE", "password": "OldPassword!99"},
        )
        self.assertEqual(ok_del.status_code, 302)
        self.assertFalse(User.objects.filter(pk=user.pk).exists())
