"""Views for laszer//cade lobby, cabinets, Cipher Score daily API, and leaderboards."""
from datetime import date
import json
import logging
from urllib.parse import urlparse

from django.http import JsonResponse
from django.shortcuts import get_object_or_404, render
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_GET, require_http_methods, require_POST

from analytics.middleware import is_bot_request
from arcade.cipher_score import (
    DIFFICULTIES,
    build_daily_metadata,
    evaluate_guesses,
    get_puzzle_date,
)
from arcade import cipher_shift
from arcade.models import ArcadeGame, ArcadeScore, resolve_player_name

logger = logging.getLogger(__name__)

SERVER_SCORED_GAMES = {"cipher-score", "cipher-shift"}

DAILY_GAME_MODES = {
    "cipher-score": {"easy", "normal", "hard"},
    "cipher-shift": {"easy", "normal", "hard"},
    "signal-lock": {"daily"},
}

DEFAULT_MODES = {
    "cipher-score": "normal",
    "cipher-shift": "normal",
    "signal-lock": "endless",
}

ALLOWED_MODES_BY_GAME = {
    "bug-zapper": {"default"},
    "cipher-score": {"easy", "normal", "hard"},
    "cipher-shift": {"easy", "normal", "hard"},
    "signal-lock": {"endless", "daily"},
    "packet-rush": {"default"},
}


def _is_same_host_origin(request) -> bool:
    host = request.get_host().split(":", 1)[0].lower()
    for header in ("HTTP_ORIGIN", "HTTP_REFERER"):
        value = request.META.get(header)
        if value:
            parsed_host = (urlparse(value).hostname or "").lower()
            if parsed_host and parsed_host != host:
                return False
    return True


def _resolve_mode_and_date(slug: str, raw_mode: str = "", raw_date: str = ""):
    default_mode = DEFAULT_MODES.get(slug, "default")
    mode = (raw_mode or default_mode).strip().lower()
    allowed = ALLOWED_MODES_BY_GAME.get(slug, {"default"})
    if mode not in allowed:
        mode = default_mode

    is_daily = mode in DAILY_GAME_MODES.get(slug, set())
    puzzle_date = None
    if is_daily:
        if raw_date:
            try:
                puzzle_date = date.fromisoformat(raw_date.strip())
            except ValueError:
                puzzle_date = get_puzzle_date()
        else:
            puzzle_date = get_puzzle_date()
    return mode, puzzle_date, is_daily


def arcade_home(request):
    """Render the laszer//cade lobby listing published games and experiments."""
    games = list(ArcadeGame.objects.filter(is_published=True))
    playable_count = sum(1 for game in games if game.is_playable)
    logger.info("laszer//cade lobby accessed (%d games)", len(games))
    return render(
        request,
        "arcade/arcade.html",
        {
            "games": games,
            "playable_count": playable_count,
        },
    )


def play_game(request, slug):
    """Render a dedicated laszer//cade cabinet page for a single published game."""
    game = get_object_or_404(ArcadeGame, slug=slug, is_published=True)
    other_games = ArcadeGame.objects.filter(is_published=True).exclude(pk=game.pk)
    mode, puzzle_date, is_daily = _resolve_mode_and_date(game.slug)
    initial_leaderboard = ArcadeScore.top_scores(
        game,
        mode=mode,
        puzzle_date=puzzle_date,
    )
    logger.info("Viewing laszer//cade cabinet: %s", game.title)
    return render(
        request,
        "arcade/game_detail.html",
        {
            "game": game,
            "other_games": other_games,
            "leaderboard_mode": mode,
            "leaderboard_is_daily": is_daily,
            "leaderboard_date": puzzle_date.isoformat() if puzzle_date else "",
            "initial_leaderboard": initial_leaderboard,
        },
    )


@require_GET
def cipher_score_daily(request):
    """Return spoiler-free metadata (and Easy anchor hints) for today's Cipher Score puzzle."""
    difficulty = request.GET.get("difficulty", "normal").strip().lower()
    if difficulty not in DIFFICULTIES:
        difficulty = "normal"
    return JsonResponse(build_daily_metadata(difficulty))


def _handle_daily_cipher_submit(request, *, game_slug: str, evaluator, score_key: str):
    """Shared JSON parsing, validation, and daily leaderboard recording for server-scored word games."""
    if len(request.body or b"") > 1024:
        return JsonResponse({"error": "payload too large"}, status=400)

    try:
        payload = json.loads((request.body or b"{}").decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        return JsonResponse({"error": "invalid json"}, status=400)

    if not isinstance(payload, dict):
        return JsonResponse({"error": "invalid payload"}, status=400)

    difficulty = str(payload.get("difficulty", "normal")).strip().lower()
    guesses = payload.get("guesses")
    record_score = bool(payload.get("record_score", True))

    try:
        result = evaluator(guesses, difficulty)
    except ValueError as exc:
        return JsonResponse({"error": str(exc)}, status=400)

    if result["completed"]:
        game = ArcadeGame.objects.filter(slug=game_slug, is_published=True).first()
        if game:
            puzzle_day = date.fromisoformat(result["date"])
            player_name = resolve_player_name(request, payload.get("player_name", ""))
            user = request.user if getattr(request, "user", None) and request.user.is_authenticated else None
            final_score = result[score_key]

            if record_score and not is_bot_request(request):
                already_recorded = ArcadeScore.objects.filter(
                    game=game,
                    mode=difficulty,
                    puzzle_date=puzzle_day,
                    player_name=player_name,
                    score=final_score,
                ).exists()
                if not already_recorded:
                    ArcadeScore.objects.create(
                        game=game,
                        mode=difficulty,
                        puzzle_date=puzzle_day,
                        user=user,
                        player_name=player_name,
                        score=final_score,
                    )

            result["player_name"] = player_name
            result["leaderboard"] = ArcadeScore.top_scores(
                game,
                mode=difficulty,
                puzzle_date=puzzle_day,
            )

    return JsonResponse(result)


@csrf_exempt
@require_POST
def cipher_score_submit(request):
    """Validate and score 1..5 guesses for today's Cipher Score puzzle and record final score."""
    return _handle_daily_cipher_submit(
        request,
        game_slug="cipher-score",
        evaluator=evaluate_guesses,
        score_key="total_score",
    )


@require_GET
def cipher_shift_daily(request):
    """Return spoiler-free metadata (and Easy anchor hints) for today's Cipher Shift puzzle."""
    difficulty = request.GET.get("difficulty", "normal").strip().lower()
    if difficulty not in cipher_shift.DIFFICULTIES:
        difficulty = "normal"
    return JsonResponse(cipher_shift.build_daily_metadata(difficulty))


@csrf_exempt
@require_POST
def cipher_shift_submit(request):
    """Validate and score 1..5 guesses for today's Cipher Shift puzzle and record peak word score."""
    return _handle_daily_cipher_submit(
        request,
        game_slug="cipher-shift",
        evaluator=cipher_shift.evaluate_guesses,
        score_key="peak_score",
    )


@csrf_exempt
@require_http_methods(["GET", "POST"])
def leaderboard(request, slug):
    """Fetch top scores (GET) or record a client-side cabinet score (POST)."""
    game = get_object_or_404(ArcadeGame, slug=slug, is_published=True)

    if request.method == "GET":
        mode, puzzle_date, is_daily = _resolve_mode_and_date(
            game.slug,
            request.GET.get("mode", ""),
            request.GET.get("date", ""),
        )
        entries = ArcadeScore.top_scores(game, mode=mode, puzzle_date=puzzle_date)
        return JsonResponse(
            {
                "game": game.slug,
                "mode": mode,
                "is_daily": is_daily,
                "puzzle_date": puzzle_date.isoformat() if puzzle_date else "",
                "entries": entries,
            }
        )

    # POST: record score for client-side cabinets (server-scored word puzzles record on try #5)
    if game.slug in SERVER_SCORED_GAMES:
        return JsonResponse(
            {"error": f"{game.title} records scores automatically on completion"},
            status=400,
        )

    if is_bot_request(request):
        return JsonResponse({"recorded": False}, status=202)

    if not _is_same_host_origin(request):
        return JsonResponse({"error": "invalid origin"}, status=403)

    if len(request.body or b"") > 512:
        return JsonResponse({"error": "payload too large"}, status=400)

    try:
        payload = json.loads((request.body or b"{}").decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        return JsonResponse({"error": "invalid json"}, status=400)

    if not isinstance(payload, dict):
        return JsonResponse({"error": "invalid payload"}, status=400)

    try:
        score = int(payload.get("score", 0))
    except (TypeError, ValueError):
        return JsonResponse({"error": "invalid score"}, status=400)

    if score <= 0 or score > 1_000_000:
        return JsonResponse({"error": "score out of bounds"}, status=400)

    mode, puzzle_date, is_daily = _resolve_mode_and_date(
        game.slug,
        str(payload.get("mode", "")),
        str(payload.get("date", "")),
    )
    player_name = resolve_player_name(request, payload.get("player_name", ""))
    user = request.user if getattr(request, "user", None) and request.user.is_authenticated else None

    ArcadeScore.objects.create(
        game=game,
        mode=mode,
        puzzle_date=puzzle_date,
        user=user,
        player_name=player_name,
        score=score,
    )

    entries = ArcadeScore.top_scores(game, mode=mode, puzzle_date=puzzle_date)
    return JsonResponse(
        {
            "recorded": True,
            "player_name": player_name,
            "score": score,
            "mode": mode,
            "is_daily": is_daily,
            "puzzle_date": puzzle_date.isoformat() if puzzle_date else "",
            "entries": entries,
        },
        status=201,
    )
