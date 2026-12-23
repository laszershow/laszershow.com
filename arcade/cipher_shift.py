"""Server-side daily puzzle engine for Cipher Shift (laszer//cade)."""
from datetime import date

from arcade.cipher_score import (
    MAX_ATTEMPTS,
    WORD_LENGTH,
    get_best_daily_word,
    get_daily_hints,
    get_daily_letter_values,
    get_puzzle_date,
    is_valid_word,
    score_word,
)

GAME_KEY = "cipher-shift"
EPOCH_DATE = date(2026, 12, 22)

DIFFICULTIES = {
    "easy": {
        "label": "Easy",
        "range_label": "1 to 26",
        "description": (
            "Separate daily cipher (1–26) with 2 anchor hints. Each tile from row 2 onward shows "
            "whether it scored higher (▲), lower (▼), or equal (=) to the tile directly above it — "
            "only your single highest-scoring word counts!"
        ),
        "hint_count": 2,
    },
    "normal": {
        "label": "Normal",
        "range_label": "1 to 26",
        "description": (
            "Separate daily cipher (1–26) with zero hints. Use each word's total and column-wise "
            "shift clues (▲ higher, ▼ lower, = same vs. the row above) to craft your single highest-scoring word."
        ),
        "hint_count": 0,
    },
    "hard": {
        "label": "Hard",
        "range_label": "-10 to +25",
        "description": (
            "Separate daily cipher with hidden negative traps (-10 to -1) and +25 jackpots. Read column "
            "shift arrows (▲ / ▼ / =) and word totals to dodge traps and land one monster peak word."
        ),
        "hint_count": 0,
    },
}


def get_puzzle_number(puzzle_date: date) -> int:
    """Return 1-indexed daily puzzle number since Cipher Shift launch epoch."""
    return max(1, (puzzle_date - EPOCH_DATE).days + 1)


def get_shift_letter_values(puzzle_date: date, difficulty: str) -> dict:
    """Return Cipher Shift's deterministic A–Z point table (independent of Cipher Score)."""
    return get_daily_letter_values(puzzle_date, difficulty, game_key=GAME_KEY)


def get_shift_hints(puzzle_date: date, difficulty: str) -> dict:
    """Return upfront revealed anchor letters for Easy mode."""
    return get_daily_hints(puzzle_date, difficulty, game_key=GAME_KEY)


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


def build_daily_metadata(difficulty: str, puzzle_date: date = None) -> dict:
    """Return spoiler-free metadata for starting a Cipher Shift puzzle."""
    day = get_puzzle_date(puzzle_date)
    meta = DIFFICULTIES[difficulty]
    return {
        "date": day.isoformat(),
        "puzzle_number": get_puzzle_number(day),
        "difficulty": difficulty,
        "difficulty_label": meta["label"],
        "range_label": meta["range_label"],
        "description": meta["description"],
        "max_attempts": MAX_ATTEMPTS,
        "word_length": WORD_LENGTH,
        "hints": get_shift_hints(day, difficulty),
    }


def evaluate_guesses(guesses: list, difficulty: str, puzzle_date: date = None) -> dict:
    """
    Validate and score 1..5 unique guesses for today's Cipher Shift puzzle.

    Each guess returns its word total and column-wise shifts relative to the
    immediately preceding guess. Final leaderboard score is the single highest
    word score (`peak_score`). Individual A–Z values remain hidden until try #5.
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
    values = get_shift_letter_values(day, difficulty)

    results = []
    prev_word = None
    for word in cleaned:
        results.append(
            {
                "word": word,
                "score": score_word(word, values),
                "shifts": compute_row_shifts(word, prev_word, values),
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

    response = {
        "date": day.isoformat(),
        "puzzle_number": get_puzzle_number(day),
        "difficulty": difficulty,
        "difficulty_label": DIFFICULTIES[difficulty]["label"],
        "attempts_used": len(cleaned),
        "attempts_left": MAX_ATTEMPTS - len(cleaned),
        "completed": completed,
        "results": results,
        "peak_score": peak_score,
        "best_word_played": best_word_played,
        "hints": get_shift_hints(day, difficulty),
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
            "best_word": get_best_daily_word(day, difficulty, game_key=GAME_KEY),
        }

    return response
