"""Views for laszer//cade lobby, cabinets, daily cipher APIs, play tokens, and leaderboards."""
from datetime import date, timedelta
import hashlib
import json
import logging
import time
from urllib.parse import urlparse

from django.conf import settings
from django.core.cache import cache
from django.core.signing import BadSignature, SignatureExpired, TimestampSigner
from django.db.models import Q
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, render
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_GET, require_http_methods, require_POST

from analytics.middleware import is_bot_request
from arcade import cipher_shift
from arcade.cipher_score import (
    DIFFICULTIES,
    build_daily_metadata,
    evaluate_guesses,
    get_puzzle_date,
)
from arcade.models import ArcadeGame, ArcadeScore, generate_arcade_callsign, resolve_player_name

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

SCORE_RULES_BY_GAME = {
    "bug-zapper": {"max_score": 100_000, "min_seconds": 2.0},
    "signal-lock": {"max_score": 200, "min_seconds": 1.0},
    "packet-rush": {"max_score": 100_000, "min_seconds": 2.0},
}
DEFAULT_SCORE_RULE = {"max_score": 100_000, "min_seconds": 1.0}
PLAY_TOKEN_MAX_AGE = 7200  # 2 hours
DUPLICATE_WINDOW_SECONDS = 15

_token_signer = TimestampSigner(salt="laszercade.play_token.v1")


def _client_key(request) -> str:
    """Return a non-reversible hashed client identifier for rate limiting (zero PII stored)."""
    forwarded = request.META.get("HTTP_X_FORWARDED_FOR", "")
    raw_ip = forwarded.split(",", 1)[0].strip() if forwarded else request.META.get("REMOTE_ADDR", "")
    return hashlib.sha256(f"laszercade-rl:{raw_ip}".encode("utf-8")).hexdigest()[:16]


def _check_rate_limit(request, bucket: str, *, limit: int, window_seconds: int = 60) -> bool:
    """Return True if the request is within the allowed rate limit, False if throttled."""
    window_id = int(time.time() // window_seconds)
    cache_key = f"rl:{bucket}:{_client_key(request)}:{window_id}"
    added = cache.add(cache_key, 1, timeout=window_seconds + 5)
    if added:
        return True
    try:
        count = cache.incr(cache_key)
    except ValueError:
        cache.set(cache_key, 1, timeout=window_seconds + 5)
        return True
    return count <= limit


def _issue_play_token(slug: str, mode: str) -> str:
    """Issue a signed play-start token embedding the game slug, mode, and server timestamp."""
    issued_at = f"{time.time():.3f}"
    return _token_signer.sign(f"{slug}:{mode}:{issued_at}")


def _verify_play_token(token: str, slug: str, *, min_seconds: float) -> tuple[bool, str]:
    """Validate a signed play-start token's authenticity, game slug, and elapsed duration."""
    if not token or not isinstance(token, str):
        return False, "missing play token"

    try:
        raw_value = _token_signer.unsign(token, max_age=PLAY_TOKEN_MAX_AGE)
    except SignatureExpired:
        return False, "play token expired"
    except BadSignature:
        return False, "invalid play token"

    parts = raw_value.split(":", 2)
    if len(parts) != 3:
        return False, "invalid play token"

    token_slug, _token_mode, issued_str = parts
    if token_slug != slug:
        return False, "play token game mismatch"

    try:
        elapsed = time.time() - float(issued_str)
    except ValueError:
        return False, "invalid play token"

    if elapsed < min_seconds:
        return False, "run completed too quickly"

    return True, ""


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


def _leaderboard_cache_key(game_slug: str, mode: str, puzzle_date) -> str:
    day_key = puzzle_date.isoformat() if puzzle_date else "all"
    return f"arcade:lb:{game_slug}:{mode}:{day_key}"


def _get_cached_leaderboard(game, *, mode: str, puzzle_date):
    ttl = int(getattr(settings, "HOT_READ_CACHE_TTL", 0))
    if ttl <= 0:
        return ArcadeScore.top_scores(game, mode=mode, puzzle_date=puzzle_date)
    key = _leaderboard_cache_key(game.slug, mode, puzzle_date)
    entries = cache.get(key)
    if entries is None:
        entries = ArcadeScore.top_scores(game, mode=mode, puzzle_date=puzzle_date)
        cache.set(key, entries, timeout=ttl)
    return entries


def _invalidate_leaderboard_cache(game_slug: str, mode: str, puzzle_date) -> None:
    cache.delete(_leaderboard_cache_key(game_slug, mode, puzzle_date))


def _fetch_lobby_champions(games: list) -> dict:
    """Return {game_id: {'player_name': str, 'score': int, 'is_daily': bool}} in a single DB query."""
    if not games:
        return {}

    query = Q()
    board_meta = {}
    for game in games:
        mode, puzzle_date, is_daily = _resolve_mode_and_date(game.slug)
        board_meta[game.pk] = (mode, puzzle_date, is_daily)
        if puzzle_date is not None:
            query |= Q(game_id=game.pk, mode=mode, puzzle_date=puzzle_date)
        else:
            query |= Q(game_id=game.pk, mode=mode, puzzle_date__isnull=True)

    champions = {}
    rows = (
        ArcadeScore.objects.filter(query)
        .order_by("game_id", "-score", "created_at")
        .values("game_id", "player_name", "score")
    )
    for row in rows:
        gid = row["game_id"]
        if gid not in champions:
            champions[gid] = {
                "player_name": row["player_name"],
                "score": row["score"],
                "is_daily": board_meta[gid][2],
            }
    return champions


def arcade_home(request):
    """Render the laszer//cade lobby listing published games, live #1 champions, and genre filters."""
    all_games = list(ArcadeGame.objects.filter(is_published=True))
    genres = sorted({g.genre.strip().lower() for g in all_games if g.genre.strip()})
    active_genre = request.GET.get("genre", "").strip().lower()
    if active_genre and active_genre not in genres:
        active_genre = ""

    games = (
        [g for g in all_games if g.genre.strip().lower() == active_genre]
        if active_genre
        else all_games
    )
    champions = _fetch_lobby_champions(games)
    for game in games:
        game.champion = champions.get(game.pk)

    playable_count = sum(1 for game in all_games if game.is_playable)
    logger.info("laszer//cade lobby accessed (%d games, genre=%s)", len(games), active_genre or "all")
    return render(
        request,
        "arcade/arcade.html",
        {
            "games": games,
            "playable_count": playable_count,
            "genres": genres,
            "active_genre": active_genre,
        },
    )


DAILY_ARCHIVE_CONFIG = {
    "cipher-shift": {
        "modes": ("normal", "easy", "hard"),
        "default_mode": "normal",
        "epoch": cipher_shift.EPOCH_DATE,
        "supports_replay": True,
    },
    "cipher-score": {
        "modes": ("normal", "easy", "hard"),
        "default_mode": "normal",
        "epoch": date(2026, 12, 21),
        "supports_replay": False,
    },
    "signal-lock": {
        "modes": ("daily",),
        "default_mode": "daily",
        "epoch": date(2026, 12, 21),
        "supports_replay": False,
    },
}


def play_game(request, slug):
    """Render a dedicated laszer//cade cabinet page for a single published game."""
    game = get_object_or_404(ArcadeGame, slug=slug, is_published=True)
    other_games = ArcadeGame.objects.filter(is_published=True).exclude(pk=game.pk)
    mode, puzzle_date, is_daily = _resolve_mode_and_date(game.slug)
    initial_leaderboard = _get_cached_leaderboard(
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
            "has_archive": game.slug in DAILY_ARCHIVE_CONFIG,
        },
    )


@require_GET
def previous_puzzles(request, slug):
    """Render the Previous Puzzles archive page with locked Live-Day Champions."""
    game = get_object_or_404(ArcadeGame, slug=slug, is_published=True)
    cfg = DAILY_ARCHIVE_CONFIG.get(game.slug)
    if not cfg:
        from django.http import Http404

        raise Http404("This cabinet does not have a daily puzzle archive.")

    active_mode = request.GET.get("mode", cfg["default_mode"]).strip().lower()
    if active_mode not in cfg["modes"]:
        active_mode = cfg["default_mode"]

    today_pt = get_puzzle_date()
    epoch = cfg["epoch"]
    past_days: list[date] = []
    cursor = today_pt - timedelta(days=1)
    while cursor >= epoch and len(past_days) < 60:
        past_days.append(cursor)
        cursor -= timedelta(days=1)

    # Fetch locked Live-Day Champions (strictly is_archive_run=False) in one query
    champions_by_date: dict[date, ArcadeScore] = {}
    if past_days:
        live_scores = (
            ArcadeScore.objects.filter(
                game=game,
                mode=active_mode,
                puzzle_date__in=past_days,
                is_archive_run=False,
            )
            .order_by("puzzle_date", "-score", "created_at")
        )
        for row in live_scores:
            if row.puzzle_date not in champions_by_date:
                champions_by_date[row.puzzle_date] = row

    archive_rows = [
        {
            "date": day,
            "date_iso": day.isoformat(),
            "puzzle_number": (day - epoch).days + 1,
            "champion": champions_by_date.get(day),
        }
        for day in past_days
    ]

    return render(
        request,
        "arcade/previous_puzzles.html",
        {
            "game": game,
            "modes": cfg["modes"],
            "active_mode": active_mode,
            "supports_replay": cfg["supports_replay"],
            "archive_rows": archive_rows,
            "today_pt": today_pt,
            "meta_description": f"Previous daily puzzles and locked live-day champions for {game.title} in laszer//cade.",
        },
    )


@csrf_exempt
@require_POST
def reroll_callsign(request):
    """Generate a fresh random retro guest callsign (rate-limited, zero DB writes)."""
    if not _is_same_host_origin(request):
        return JsonResponse({"error": "invalid origin"}, status=403)
    if not _check_rate_limit(request, "callsign_reroll", limit=30, window_seconds=60):
        return JsonResponse({"error": "rate limit exceeded"}, status=429)
    return JsonResponse({"callsign": generate_arcade_callsign()})


@csrf_exempt
@require_POST
def play_token(request, slug):
    """Issue a signed play-start token for a client-side laszer//cade cabinet."""
    game = get_object_or_404(ArcadeGame, slug=slug, is_published=True)
    if game.slug in SERVER_SCORED_GAMES:
        return JsonResponse({"error": "play tokens are only used for client-side cabinets"}, status=400)

    if not _is_same_host_origin(request):
        return JsonResponse({"error": "invalid origin"}, status=403)

    if not _check_rate_limit(request, f"play_token:{slug}", limit=30, window_seconds=60):
        return JsonResponse({"error": "rate limit exceeded"}, status=429)

    mode = DEFAULT_MODES.get(game.slug, "default")
    if request.body:
        try:
            payload = json.loads(request.body.decode("utf-8"))
            if isinstance(payload, dict) and payload.get("mode"):
                mode, _day, _is_daily = _resolve_mode_and_date(game.slug, str(payload.get("mode", "")))
        except (UnicodeDecodeError, json.JSONDecodeError):
            pass

    return JsonResponse(
        {
            "game": game.slug,
            "mode": mode,
            "token": _issue_play_token(game.slug, mode),
        }
    )


def _get_seed_revision(game_slug: str) -> int:
    """Return the active manual seed revision for a daily arcade cabinet."""
    rev = (
        ArcadeGame.objects.filter(slug=game_slug)
        .values_list("daily_seed_revision", flat=True)
        .first()
    )
    return int(rev or 0)


def _apply_edge_cache(response, *, max_age: int = 30, s_maxage: int = 60, swr: int = 120):
    """Attach public edge-caching headers for read-only arcade APIs."""
    response["Cache-Control"] = (
        f"public, max-age={max_age}, s-maxage={s_maxage}, stale-while-revalidate={swr}"
    )
    return response


@require_GET
def cipher_score_daily(request):
    """Return spoiler-free metadata (and Easy anchor hints) for today's Cipher Score puzzle."""
    difficulty = request.GET.get("difficulty", "normal").strip().lower()
    if difficulty not in DIFFICULTIES:
        difficulty = "normal"
    resp = JsonResponse(
        build_daily_metadata(difficulty, seed_revision=_get_seed_revision("cipher-score"))
    )
    return _apply_edge_cache(resp)


def _handle_daily_cipher_submit(request, *, game_slug: str, evaluator, score_key: str):
    """Shared JSON parsing, validation, rate limiting, and daily leaderboard recording."""
    if not _check_rate_limit(request, f"cipher_submit:{game_slug}", limit=30, window_seconds=60):
        return JsonResponse({"error": "rate limit exceeded"}, status=429)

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

    puzzle_date_arg = None
    if game_slug == "cipher-shift" and payload.get("date"):
        try:
            puzzle_date_arg, _is_archive = cipher_shift.resolve_archive_date(payload.get("date"))
        except ValueError as exc:
            return JsonResponse({"error": str(exc)}, status=400)

    try:
        result = evaluator(
            guesses,
            difficulty,
            puzzle_date=puzzle_date_arg,
            seed_revision=_get_seed_revision(game_slug),
        )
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
                is_archive_run = puzzle_day < get_puzzle_date()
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
                        is_archive_run=is_archive_run,
                    )
                    _invalidate_leaderboard_cache(game.slug, difficulty, puzzle_day)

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
    """Return spoiler-free metadata (and anchor hints) for today's or an archive Cipher Shift puzzle."""
    difficulty = request.GET.get("difficulty", "normal").strip().lower()
    if difficulty not in cipher_shift.DIFFICULTIES:
        difficulty = "normal"
    try:
        target_date, _is_archive = cipher_shift.resolve_archive_date(request.GET.get("date"))
    except ValueError as exc:
        return JsonResponse({"error": str(exc)}, status=400)
    resp = JsonResponse(
        cipher_shift.build_daily_metadata(
            difficulty,
            puzzle_date=target_date,
            seed_revision=_get_seed_revision("cipher-shift"),
        )
    )
    return _apply_edge_cache(resp)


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
    """Fetch top scores (GET) or record a verified client-side cabinet score (POST)."""
    game = get_object_or_404(ArcadeGame, slug=slug, is_published=True)

    if request.method == "GET":
        mode, puzzle_date, is_daily = _resolve_mode_and_date(
            game.slug,
            request.GET.get("mode", ""),
            request.GET.get("date", ""),
        )
        entries = _get_cached_leaderboard(game, mode=mode, puzzle_date=puzzle_date)
        resp = JsonResponse(
            {
                "game": game.slug,
                "mode": mode,
                "is_daily": is_daily,
                "puzzle_date": puzzle_date.isoformat() if puzzle_date else "",
                "entries": entries,
            }
        )
        return _apply_edge_cache(resp)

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

    if not _check_rate_limit(request, f"leaderboard:{slug}", limit=20, window_seconds=60):
        return JsonResponse({"error": "rate limit exceeded"}, status=429)

    if len(request.body or b"") > 1024:
        return JsonResponse({"error": "payload too large"}, status=400)

    try:
        payload = json.loads((request.body or b"{}").decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        return JsonResponse({"error": "invalid json"}, status=400)

    if not isinstance(payload, dict):
        return JsonResponse({"error": "invalid payload"}, status=400)

    rules = SCORE_RULES_BY_GAME.get(game.slug, DEFAULT_SCORE_RULE)
    ok, token_error = _verify_play_token(
        payload.get("play_token", ""),
        game.slug,
        min_seconds=rules["min_seconds"],
    )
    if not ok:
        return JsonResponse({"error": token_error}, status=400)

    try:
        score = int(payload.get("score", 0))
    except (TypeError, ValueError):
        return JsonResponse({"error": "invalid score"}, status=400)

    if score <= 0 or score > rules["max_score"]:
        return JsonResponse({"error": "score out of bounds"}, status=400)

    mode, puzzle_date, is_daily = _resolve_mode_and_date(
        game.slug,
        str(payload.get("mode", "")),
        str(payload.get("date", "")),
    )
    player_name = resolve_player_name(request, payload.get("player_name", ""))
    user = request.user if getattr(request, "user", None) and request.user.is_authenticated else None

    recent_cutoff = timezone.now() - timedelta(seconds=DUPLICATE_WINDOW_SECONDS)
    is_duplicate = ArcadeScore.objects.filter(
        game=game,
        mode=mode,
        puzzle_date=puzzle_date,
        player_name=player_name,
        score=score,
        created_at__gte=recent_cutoff,
    ).exists()

    if not is_duplicate:
        is_archive_run = bool(puzzle_date and puzzle_date < get_puzzle_date())
        ArcadeScore.objects.create(
            game=game,
            mode=mode,
            puzzle_date=puzzle_date,
            user=user,
            player_name=player_name,
            score=score,
            is_archive_run=is_archive_run,
        )
        _invalidate_leaderboard_cache(game.slug, mode, puzzle_date)

    entries = ArcadeScore.top_scores(game, mode=mode, puzzle_date=puzzle_date)
    return JsonResponse(
        {
            "recorded": not is_duplicate,
            "duplicate": is_duplicate,
            "player_name": player_name,
            "score": score,
            "mode": mode,
            "is_daily": is_daily,
            "puzzle_date": puzzle_date.isoformat() if puzzle_date else "",
            "entries": entries,
        },
        status=200 if is_duplicate else 201,
    )
