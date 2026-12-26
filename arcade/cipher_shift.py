"""Server-side daily puzzle engine for Cipher Shift (laszer//cade)."""
from bisect import bisect_right
from datetime import date
from functools import lru_cache

from arcade.cipher_score import (
    ALPHABET,
    CONSONANTS,
    MAX_ATTEMPTS,
    VOWELS,
    WORD_LENGTH,
    _daily_rng,
    get_puzzle_date,
    is_valid_word,
    load_word_set,
    score_word,
)

GAME_KEY = "cipher-shift"
EPOCH_DATE = date(2026, 12, 22)

DIFFICULTIES = {
    "easy": {
        "label": "Easy",
        "range_label": "1 to 26",
        "description": (
            "Separate daily cipher (1–26) with 4 anchor hints and live discovered letter hierarchy. "
            "Only your single highest-scoring word counts!"
        ),
        "hint_count": 4,
        "hint_vowels": 2,
        "hint_consonants": 2,
        "show_hierarchy": True,
    },
    "normal": {
        "label": "Normal",
        "range_label": "1 to 26",
        "description": (
            "Separate daily cipher (1–26) with 2 anchor hints and live discovered letter hierarchy. "
            "Only your single highest-scoring word counts!"
        ),
        "hint_count": 2,
        "hint_vowels": 1,
        "hint_consonants": 1,
        "show_hierarchy": True,
    },
    "hard": {
        "label": "Hard",
        "range_label": "1 to 26",
        "description": (
            "Separate daily cipher (1–26) with zero starting anchor hints and live discovered letter hierarchy. "
            "Only your single highest-scoring word counts!"
        ),
        "hint_count": 0,
        "hint_vowels": 0,
        "hint_consonants": 0,
        "show_hierarchy": True,
    },
}


def get_puzzle_number(puzzle_date: date) -> int:
    """Return 1-indexed daily puzzle number since Cipher Shift launch epoch."""
    return max(1, (puzzle_date - EPOCH_DATE).days + 1)


def resolve_archive_date(raw_date: str | None = None) -> tuple[date, bool]:
    """
    Validate an optional YYYY-MM-DD archive date against [EPOCH_DATE, today].

    Returns (puzzle_date, is_archive). Raises ValueError on invalid, pre-epoch,
    or future dates so players can never peek ahead at upcoming puzzles.
    """
    today = get_puzzle_date()
    cleaned = str(raw_date or "").strip()
    if not cleaned:
        return today, False

    try:
        target = date.fromisoformat(cleaned)
    except ValueError as exc:
        raise ValueError("Invalid date format (expected YYYY-MM-DD).") from exc

    if target > today:
        raise ValueError("Future puzzles are not available yet.")
    if target < EPOCH_DATE:
        raise ValueError(f"Archive begins on {EPOCH_DATE.isoformat()}.")
    return target, target < today


@lru_cache(maxsize=128)
def get_shift_letter_values(
    puzzle_date: date,
    difficulty: str,
    seed_revision: int = 0,
) -> dict:
    """Return Cipher Shift's deterministic A–Z point table (1–26 on all difficulties)."""
    if difficulty not in DIFFICULTIES:
        raise ValueError(f"Unknown difficulty: {difficulty}")

    rng = _daily_rng(
        puzzle_date,
        difficulty,
        salt="values",
        game_key=GAME_KEY,
        seed_revision=seed_revision,
    )
    pool = list(range(1, 27))
    rng.shuffle(pool)
    return dict(zip(ALPHABET, pool))


@lru_cache(maxsize=128)
def get_shift_hints(
    puzzle_date: date,
    difficulty: str,
    seed_revision: int = 0,
) -> dict:
    """Return upfront revealed anchor letters (Easy: 4, Normal: 2, Hard: 0)."""
    meta = DIFFICULTIES[difficulty]
    if meta["hint_count"] <= 0:
        return {}

    values = get_shift_letter_values(puzzle_date, difficulty, seed_revision=seed_revision)
    rng = _daily_rng(
        puzzle_date,
        difficulty,
        salt="hints",
        game_key=GAME_KEY,
        seed_revision=seed_revision,
    )
    picked_vowels = rng.sample(VOWELS, meta["hint_vowels"])
    picked_consonants = rng.sample(CONSONANTS, meta["hint_consonants"])
    return {ch: values[ch] for ch in sorted(picked_vowels + picked_consonants)}


@lru_cache(maxsize=64)
def get_score_distribution(
    puzzle_date: date,
    difficulty: str,
    seed_revision: int = 0,
) -> dict:
    """Cache sorted dictionary scores and best word for exact percentile lookups (zero DB storage)."""
    values = get_shift_letter_values(puzzle_date, difficulty, seed_revision=seed_revision)
    scores = []
    best_word = ""
    best_score = -10**9

    for word in load_word_set():
        pts = sum(values[ch] for ch in word)
        scores.append(pts)
        if pts > best_score or (pts == best_score and word < best_word):
            best_score = pts
            best_word = word

    scores.sort()
    return {
        "scores": tuple(scores),
        "total": len(scores),
        "best_word": best_word,
        "best_score": best_score,
    }


def get_word_ranking(
    score: int,
    puzzle_date: date,
    difficulty: str,
    seed_revision: int = 0,
) -> dict:
    """Compute exact rank and percentile for a word score against the full dictionary."""
    dist = get_score_distribution(puzzle_date, difficulty, seed_revision=seed_revision)
    total = dist["total"]
    if total == 0:
        return {"rank": 1, "total_words": 0, "percentile": 100.0, "top_percent": 0.1}

    # Count words strictly greater than `score` for competition rank (1 = highest)
    greater_count = total - bisect_right(dist["scores"], score)
    rank = greater_count + 1
    at_or_below = total - greater_count
    percentile = round((at_or_below / total) * 100.0, 1)
    top_percent = round(max(0.01, (rank / total) * 100.0), 1)
    if top_percent == 0.0:
        top_percent = 0.1

    return {
        "rank": rank,
        "total_words": total,
        "percentile": percentile,
        "top_percent": top_percent,
    }


def compute_row_shifts(word: str, prev_word: str | None, letter_values: dict) -> list[str]:
    """
    Compare each tile in `word` against the same column in `prev_word`.

    Row 1 (`prev_word` is None) is always neutral across all 5 slots.
    Subsequent rows return "up" (higher), "down" (lower), or "neutral" (equal).
    """
    if prev_word is None:
        return ["neutral"] * WORD_LENGTH

    shifts = []
    for curr_ch, prev_ch in zip(word, prev_word):
        curr_val = letter_values[curr_ch]
        prev_val = letter_values[prev_ch]
        if curr_val > prev_val:
            shifts.append("up")
        elif curr_val < prev_val:
            shifts.append("down")
        else:
            shifts.append("neutral")
    return shifts


def build_discovered_hierarchy(results: list[dict]) -> list[str]:
    """
    Derive clean, readable descending letter chains from observed column shifts.

    Example: if Q > A and S > Q are observed, returns ["S > Q > A"].
    Independent pairs stay separate: ["S > Q > A", "T > U"].
    """
    if len(results) < 2:
        return []

    edges: dict[str, set[str]] = {}
    for row_idx in range(1, len(results)):
        prev_word = results[row_idx - 1]["word"]
        curr_word = results[row_idx]["word"]
        shifts = results[row_idx]["shifts"]
        for curr_ch, prev_ch, shift in zip(curr_word, prev_word, shifts):
            if shift == "up" and curr_ch != prev_ch:
                edges.setdefault(curr_ch, set()).add(prev_ch)
                edges.setdefault(prev_ch, set())
            elif shift == "down" and curr_ch != prev_ch:
                edges.setdefault(prev_ch, set()).add(curr_ch)
                edges.setdefault(curr_ch, set())

    if not edges:
        return []

    # Compute full reachability (memoized) to remove redundant transitive edges
    @lru_cache(maxsize=64)
    def reachable(node: str) -> frozenset[str]:
        seen = set()
        stack = list(edges.get(node, ()))
        while stack:
            nxt = stack.pop()
            if nxt in seen:
                continue
            seen.add(nxt)
            stack.extend(edges.get(nxt, ()))
        return frozenset(seen)

    reduced: dict[str, list[str]] = {}
    for u, nbrs in edges.items():
        direct = []
        for v in sorted(nbrs):
            is_transitive = any(v in reachable(w) for w in nbrs if w != v)
            if not is_transitive:
                direct.append(v)
        reduced[u] = direct

    # Build clean descending chains by greedily following unused direct edges
    # starting from highest-order nodes (nodes with fewest incoming edges)
    indegree = {node: 0 for node in reduced}
    for u, nbrs in reduced.items():
        for v in nbrs:
            indegree[v] = indegree.get(v, 0) + 1

    edge_used: set[tuple[str, str]] = set()
    chains: list[str] = []

    def longest_unused_path(start: str) -> list[str]:
        best = [start]
        for nxt in reduced.get(start, ()):
            if (start, nxt) in edge_used:
                continue
            candidate = [start] + longest_unused_path(nxt)
            if len(candidate) > len(best):
                best = candidate
        return best

    start_candidates = sorted(
        reduced.keys(),
        key=lambda n: (indegree.get(n, 0), -len(reduced.get(n, ())), n),
    )

    for node in start_candidates:
        while any((node, nxt) not in edge_used for nxt in reduced.get(node, ())):
            path = longest_unused_path(node)
            if len(path) < 2:
                break
            for a, b in zip(path, path[1:]):
                edge_used.add((a, b))
            chains.append(" > ".join(path))

    chains.sort(key=lambda c: (-len(c), c))
    return chains


def build_daily_metadata(
    difficulty: str,
    puzzle_date: date = None,
    seed_revision: int = 0,
) -> dict:
    """Return spoiler-free metadata for starting a Cipher Shift puzzle."""
    day = get_puzzle_date(puzzle_date)
    today = get_puzzle_date()
    meta = DIFFICULTIES[difficulty]
    return {
        "date": day.isoformat(),
        "puzzle_number": get_puzzle_number(day),
        "is_archive": day < today,
        "min_date": EPOCH_DATE.isoformat(),
        "max_date": today.isoformat(),
        "seed_revision": seed_revision,
        "difficulty": difficulty,
        "difficulty_label": meta["label"],
        "range_label": meta["range_label"],
        "description": meta["description"],
        "max_attempts": MAX_ATTEMPTS,
        "word_length": WORD_LENGTH,
        "hints": get_shift_hints(day, difficulty, seed_revision=seed_revision),
        "show_hierarchy": meta["show_hierarchy"],
    }


def evaluate_guesses(
    guesses: list,
    difficulty: str,
    puzzle_date: date = None,
    seed_revision: int = 0,
) -> dict:
    """
    Validate and score 1..5 unique guesses for today's Cipher Shift puzzle.

    Each guess returns its word total, exact dictionary percentile ranking, and
    column-wise shifts relative to the immediately preceding guess. Final
    leaderboard score is the single highest word score (`peak_score`).
    Individual A–Z values remain hidden until try #5.
    """
    if difficulty not in DIFFICULTIES:
        raise ValueError("Invalid difficulty. Choose easy, normal, or hard.")

    if not isinstance(guesses, list) or not (1 <= len(guesses) <= MAX_ATTEMPTS):
        raise ValueError(f"Submit between 1 and {MAX_ATTEMPTS} words.")

    cleaned = []
    seen = set()
    for raw in guesses:
        word = str(raw or "").strip().upper()
        if len(word) != WORD_LENGTH or not word.isalpha():
            raise ValueError("Every guess must be a 5-letter word (A–Z).")
        if word in seen:
            raise ValueError(f"{word} was already used — try a different word.")
        if not is_valid_word(word):
            raise ValueError(f"{word} is not in the 5-letter word list.")
        seen.add(word)
        cleaned.append(word)

    day = get_puzzle_date(puzzle_date)
    values = get_shift_letter_values(day, difficulty, seed_revision=seed_revision)
    meta = DIFFICULTIES[difficulty]
    dist = get_score_distribution(day, difficulty, seed_revision=seed_revision)

    results = []
    prev_word = None
    for word in cleaned:
        pts = score_word(word, values)
        ranking = get_word_ranking(pts, day, difficulty, seed_revision=seed_revision)
        results.append(
            {
                "word": word,
                "score": pts,
                "shifts": compute_row_shifts(word, prev_word, values),
                "rank": ranking["rank"],
                "total_words": ranking["total_words"],
                "percentile": ranking["percentile"],
                "top_percent": ranking["top_percent"],
            }
        )
        prev_word = word

    peak_score = max(item["score"] for item in results)
    best_word_played = ""
    for item in results:
        is_peak = item["score"] == peak_score
        item["is_peak"] = is_peak
        if is_peak and not best_word_played:
            best_word_played = item["word"]

    completed = len(cleaned) == MAX_ATTEMPTS
    peak_ranking = get_word_ranking(peak_score, day, difficulty, seed_revision=seed_revision)
    hierarchy = build_discovered_hierarchy(results) if meta["show_hierarchy"] else []

    response = {
        "date": day.isoformat(),
        "puzzle_number": get_puzzle_number(day),
        "seed_revision": seed_revision,
        "difficulty": difficulty,
        "difficulty_label": meta["label"],
        "attempts_used": len(cleaned),
        "attempts_left": MAX_ATTEMPTS - len(cleaned),
        "completed": completed,
        "results": results,
        "peak_score": peak_score,
        "peak_rank": peak_ranking["rank"],
        "peak_percentile": peak_ranking["percentile"],
        "peak_top_percent": peak_ranking["top_percent"],
        "total_words": dist["total"],
        "best_word_played": best_word_played,
        "hints": get_shift_hints(day, difficulty, seed_revision=seed_revision),
        "show_hierarchy": meta["show_hierarchy"],
        "hierarchy": hierarchy,
    }

    if completed:
        sorted_letters = sorted(values.items(), key=lambda pair: (-pair[1], pair[0]))
        response["reveal"] = {
            "letter_values": values,
            "word_breakdowns": [
                {
                    "word": item["word"],
                    "score": item["score"],
                    "is_peak": item["is_peak"],
                    "letters": [
                        {
                            "letter": ch,
                            "value": values[ch],
                            "shift": shift,
                        }
                        for ch, shift in zip(item["word"], item["shifts"])
                    ],
                }
                for item in results
            ],
            "top_letters": [
                {"letter": ch, "value": val} for ch, val in sorted_letters[:3]
            ],
            "lowest_letters": [
                {"letter": ch, "value": val} for ch, val in sorted_letters[-3:]
            ],
            "best_word": {
                "word": dist["best_word"],
                "score": dist["best_score"],
            },
        }

    return response
