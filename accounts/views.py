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
from focus.models import BlogComment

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


def _build_profile_context(request, profile_user, *, profile_form=None, delete_form=None) -> dict:
    """Build unified player hub context for /u/<username>/ (public stats + owner settings)."""
    profile = UserProfile.for_user(profile_user)
    scores_qs = ArcadeScore.objects.filter(user=profile_user, game__is_published=True)

    best_scores = list(
        scores_qs.values("game__title", "game__slug", "mode")
        .annotate(best_score=Max("score"))
        .order_by("game__title", "mode")
    )
    total_runs = scores_qs.count()
    cabinets_played = scores_qs.values("game_id").distinct().count()
    recent_runs = list(
        scores_qs.select_related("game").order_by("-created_at", "-id")[:10]
    )

    comments_qs = BlogComment.objects.filter(
        author=profile_user,
        is_approved=True,
        is_deleted=False,
        entry__is_published=True,
    ).select_related("entry")
    comment_count = comments_qs.count()
    recent_comments = list(comments_qs.order_by("-created_at", "-id")[:5])

    is_owner = request.user.is_authenticated and request.user.pk == profile_user.pk
    context = {
        "profile_user": profile_user,
        "profile": profile,
        "best_scores": best_scores,
        "total_runs": total_runs,
        "cabinets_played": cabinets_played,
        "recent_runs": recent_runs,
        "comment_count": comment_count,
        "recent_comments": recent_comments,
        "is_owner": is_owner,
        "meta_description": f"Public arcade profile for @{profile_user.username} on laszershow.com.",
    }
    if is_owner:
        context["profile_form"] = profile_form or ProfileUpdateForm(
            initial={"email": profile_user.email, "bio": profile.bio}
        )
        context["claim_form"] = ClaimCallsignForm()
        context["delete_form"] = delete_form or DeleteAccountForm(profile_user)
        context["delete_form_open"] = delete_form is not None
    return context


def profile_view(request, username):
    """Unified player hub: public stats, activity, and inline account settings for the owner."""
    profile_user = get_object_or_404(User, username__iexact=username)
    context = _build_profile_context(request, profile_user)
    return render(request, "accounts/profile.html", context)


@login_required
def settings_view(request):
    """Handle profile updates and redirect GETs to the unified player hub settings section."""
    profile = UserProfile.for_user(request.user)

    if request.method == "POST":
        profile_form = ProfileUpdateForm(request.POST)
        if profile_form.is_valid():
            request.user.email = profile_form.cleaned_data["email"]
            request.user.save(update_fields=["email"])
            profile.bio = profile_form.cleaned_data["bio"]
            profile.save(update_fields=["bio", "updated_at"])
            messages.success(request, "Profile updated.")
            return redirect(f"{reverse('user_profile', kwargs={'username': request.user.username})}#settings")

        context = _build_profile_context(request, request.user, profile_form=profile_form)
        return render(request, "accounts/profile.html", context, status=400)

    return redirect(f"{reverse('user_profile', kwargs={'username': request.user.username})}#settings")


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
    return redirect(f"{reverse('user_profile', kwargs={'username': request.user.username})}#settings")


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

    context = _build_profile_context(request, request.user, delete_form=form)
    return render(request, "accounts/profile.html", context, status=400)
