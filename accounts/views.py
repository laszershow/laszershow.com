"""Views for user registration, login/logout, profiles, callsign claiming, and account deletion."""
import hashlib
import logging

from django.contrib import messages
from django.contrib.auth import get_user_model, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView
from django.core.cache import cache
from django.db.models import Max
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_POST

from accounts.forms import (
    ClaimCallsignForm,
    DeleteAccountForm,
    ProfileUpdateForm,
    SignupForm,
)
from accounts.models import UserProfile
from arcade.models import ArcadeScore

logger = logging.getLogger(__name__)
User = get_user_model()

SIGNUP_RATE_LIMIT = 5
SIGNUP_RATE_WINDOW = 3600  # 1 hour


def _signup_rate_key(request) -> str:
    forwarded = request.META.get("HTTP_X_FORWARDED_FOR", "")
    ip = forwarded.split(",", 1)[0].strip() if forwarded else request.META.get("REMOTE_ADDR", "")
    digest = hashlib.sha256((ip or "unknown").encode("utf-8")).hexdigest()[:24]
    return f"accounts_signup_rate:{digest}"


def claim_guest_callsign_scores(user, callsign: str) -> int:
    """Attach unowned ArcadeScore rows matching `callsign` to `user`."""
    clean = (callsign or "").strip()
    if not clean:
        return 0
    qs = ArcadeScore.objects.filter(user__isnull=True, player_name__iexact=clean)
    claimed = qs.update(user=user, player_name=user.username)
    if claimed:
        profile = UserProfile.for_user(user)
        existing = list(profile.claimed_callsigns or [])
        if clean not in existing:
            existing.append(clean)
            profile.claimed_callsigns = existing[:20]
            profile.save(update_fields=["claimed_callsigns", "updated_at"])
    return claimed


class NeonLoginView(LoginView):
    template_name = "accounts/login.html"
    redirect_authenticated_user = True


def signup_view(request):
    """Register a new lightweight account with honeypot and rate limiting."""
    if request.user.is_authenticated:
        return redirect("user_profile", username=request.user.username)

    if request.method == "POST":
        rate_key = _signup_rate_key(request)
        recent_signups = cache.get(rate_key, 0)
        if recent_signups >= SIGNUP_RATE_LIMIT:
            form = SignupForm(request.POST)
            form.add_error(None, "Too many signup attempts from this connection. Please try again later.")
            return render(request, "accounts/signup.html", {"form": form}, status=429)

        form = SignupForm(request.POST)
        if form.is_valid():
            user = form.save()
            UserProfile.for_user(user)
            cache.set(rate_key, recent_signups + 1, timeout=SIGNUP_RATE_WINDOW)

            callsign = (form.cleaned_data.get("guest_callsign") or "").strip()
            claimed = 0
            if form.cleaned_data.get("claim_guest_scores") and callsign:
                claimed = claim_guest_callsign_scores(user, callsign)

            login(request, user)
            if claimed:
                messages.success(
                    request,
                    f"Welcome, @{user.username}! Claimed {claimed} guest arcade score(s) from {callsign}.",
                )
            else:
                messages.success(request, f"Welcome, @{user.username}!")
            logger.info("New account registered: %s (claimed=%d)", user.username, claimed)
            return redirect("user_profile", username=user.username)
    else:
        form = SignupForm()

    return render(request, "accounts/signup.html", {"form": form})


@require_POST
def logout_view(request):
    """Log out the current user via POST."""
    logout(request)
    messages.info(request, "You have been logged out.")
    return redirect("home")


def profile_view(request, username):
    """Public profile page showing bio and personal best arcade scores."""
    profile_user = get_object_or_404(User, username__iexact=username)
    profile = UserProfile.for_user(profile_user)

    best_scores = list(
        ArcadeScore.objects.filter(user=profile_user, game__is_published=True)
        .values("game__title", "game__slug", "mode")
        .annotate(best_score=Max("score"))
        .order_by("game__title", "mode")
    )
    total_runs = ArcadeScore.objects.filter(user=profile_user).count()
    is_owner = request.user.is_authenticated and request.user.pk == profile_user.pk

    return render(
        request,
        "accounts/profile.html",
        {
            "profile_user": profile_user,
            "profile": profile,
            "best_scores": best_scores,
            "total_runs": total_runs,
            "is_owner": is_owner,
            "meta_description": f"Public arcade profile for @{profile_user.username} on laszershow.com.",
        },
    )


@login_required
def settings_view(request):
    """Account settings: update bio/email, claim guest scores, password change, delete account."""
    profile = UserProfile.for_user(request.user)

    if request.method == "POST":
        profile_form = ProfileUpdateForm(request.POST)
        if profile_form.is_valid():
            request.user.email = profile_form.cleaned_data["email"]
            request.user.save(update_fields=["email"])
            profile.bio = profile_form.cleaned_data["bio"]
            profile.save(update_fields=["bio", "updated_at"])
            messages.success(request, "Profile updated.")
            return redirect("account_settings")
    else:
        profile_form = ProfileUpdateForm(
            initial={"email": request.user.email, "bio": profile.bio}
        )

    return render(
        request,
        "accounts/settings.html",
        {
            "profile": profile,
            "profile_form": profile_form,
            "claim_form": ClaimCallsignForm(),
            "delete_form": DeleteAccountForm(request.user),
        },
    )


@login_required
@require_POST
def claim_scores_view(request):
    """Attach past unowned guest ArcadeScore rows matching a callsign to the current user."""
    form = ClaimCallsignForm(request.POST)
    if form.is_valid():
        callsign = form.cleaned_data["callsign"]
        claimed = claim_guest_callsign_scores(request.user, callsign)
        if claimed:
            messages.success(
                request,
                f"Claimed {claimed} arcade score(s) from guest callsign '{callsign}'.",
            )
        else:
            messages.info(
                request,
                f"No unclaimed guest scores were found for '{callsign}'.",
            )
    else:
        messages.error(request, "Please enter a valid guest callsign.")
    return redirect("account_settings")


@login_required
@require_POST
def delete_account_view(request):
    """Permanently delete the authenticated user's account after password + DELETE confirmation."""
    form = DeleteAccountForm(request.user, request.POST)
    if form.is_valid():
        user = request.user
        username = user.username
        logout(request)
        user.delete()
        logger.info("User deleted their account: %s", username)
        messages.info(request, "Your account has been permanently deleted.")
        return redirect(reverse("home"))

    profile = UserProfile.for_user(request.user)
    return render(
        request,
        "accounts/settings.html",
        {
            "profile": profile,
            "profile_form": ProfileUpdateForm(
                initial={"email": request.user.email, "bio": profile.bio}
            ),
            "claim_form": ClaimCallsignForm(),
            "delete_form": form,
        },
        status=400,
    )
