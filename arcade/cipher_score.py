"""Server-side daily puzzle engine for Cipher Score (laszer//cade)."""
from datetime import date
from functools import lru_cache
import hashlib
from pathlib import Path
import random
import string
from zoneinfo import ZoneInfo

from django.utils import timezone

WORDS_FILE = Path(__file__).resolve().parent / "data" / "words_5.txt"
EPOCH_DATE = date(2026, 12, 21)
PUZZLE_TIMEZONE = ZoneInfo("America/Los_Angeles")
ALPHABET = tuple(string.ascii_uppercase)
VOWELS = ("A", "E", "I", "O", "U")
CONSONANTS = tuple(ch for ch in ALPHABET if ch not in VOWELS)

MAX_ATTEMPTS = 5
WORD_LENGTH = 5

HARD_VALUE_POOL = (
    -10, -8, -6, -4, -3, -1,
    1, 2, 3, 4, 5, 6, 7, 8, 9, 10,
    12, 13, 15, 16, 18, 19, 21, 22, 24, 25,
)

DIFFICULTIES = {
    "easy": {
        "label": "Easy",
        "range_label": "1 to 26",
        "description": "Separate daily cipher (1–26) with 2 anchor letters revealed. 5 unique words, no repeats.",
        "hint_count": 2,
    },
    "normal": {
        "label": "Normal",
        "range_label": "1 to 26",
        "description": "Separate daily cipher (1–26) with zero hints. 5 unique words, no repeats.",
        "hint_count": 0,
    },
    "hard": {
        "label": "Hard",
        "range_label": "-10 to +25",
        "description": "Separate daily cipher with hidden negative traps (-10 to -1) and +25 jackpots. 5 unique words, no repeats.",
        "hint_count": 0,
    },
}


@lru_cache(maxsize=1)
def load_word_set() -> frozenset:
    """Load the bundled 5-letter uppercase English word dictionary into memory."""
    words = {
        line.strip().upper()
        for line in WORDS_FILE.read_text(encoding="utf-8").splitlines()
        if len(line.strip()) == WORD_LENGTH and line.strip().isalpha()
    }
    return frozenset(words)


def is_valid_word(word: str) -> bool:
    """Return True if word is an accepted 5-letter English word."""
    return len(word) == WORD_LENGTH and word.isalpha() and word.upper() in load_word_set()


def get_puzzle_date(puzzle_date: date = None) -> date:
    """Return the active Pacific (America/Los_Angeles) puzzle date."""
    if puzzle_date is not None:
        return puzzle_date
    return timezone.now().astimezone(PUZZLE_TIMEZONE).date()


def get_puzzle_number(puzzle_date: date) -> int:
    """Return 1-indexed daily puzzle number since launch epoch."""
    return max(1, (puzzle_date - EPOCH_DATE).days + 1)


def _daily_rng(
    puzzle_date: date,
    difficulty: str,
    salt: str = "values",
    game_key: str = "cipher-score",
    seed_revision: int = 0,
) -> random.Random:
    suffix = f":rev{seed_revision}" if seed_revision else ""
    seed_input = f"laszercade:{game_key}:{puzzle_date.isoformat()}:{difficulty}:{salt}{suffix}"
    digest = hashlib.sha256(seed_input.encode("utf-8")).hexdigest()
    return random.Random(int(digest, 16))


@lru_cache(maxsize=128)
def get_daily_letter_values(
    puzzle_date: date,
    difficulty: str,
    game_key: str = "cipher-score",
    seed_revision: int = 0,
) -> dict:
    """Return the deterministic A–Z score mapping for a given date, difficulty, and game."""
    if difficulty not in DIFFICULTIES:
        raise ValueError(f"Unknown difficulty: {difficulty}")

    rng = _daily_rng(
        puzzle_date,
        difficulty,
        salt="values",
        game_key=game_key,
        seed_revision=seed_revision,
    )
    if difficulty == "hard":
        pool = list(HARD_VALUE_POOL)
    else:
        pool = list(range(1, 27))

    rng.shuffle(pool)
    return dict(zip(ALPHABET, pool))


@lru_cache(maxsize=128)
def get_daily_hints(
    puzzle_date: date,
    difficulty: str,
    game_key: str = "cipher-score",
    seed_revision: int = 0,
) -> dict:
    """Return upfront revealed anchor letters (1 vowel + 1 consonant on Easy, empty otherwise)."""
    if difficulty != "easy":
        return {}

    values = get_daily_letter_values(
        puzzle_date,
        difficulty,
        game_key=game_key,
        seed_revision=seed_revision,
    )
    rng = _daily_rng(
        puzzle_date,
        difficulty,
        salt="hints",
        game_key=game_key,
        seed_revision=seed_revision,
    )
    vowel = rng.choice(VOWELS)
    consonant = rng.choice(CONSONANTS)
    return {vowel: values[vowel], consonant: values[consonant]}


def score_word(word: str, letter_values: dict) -> int:
    """Compute the total point value of a 5-letter word."""
    return sum(letter_values[ch] for ch in word.upper())


@lru_cache(maxsize=128)
def get_best_daily_word(
    puzzle_date: date,
    difficulty: str,
    game_key: str = "cipher-score",
    seed_revision: int = 0,
) -> dict:
    """Find the highest-scoring valid 5-letter word for today's letter values."""
    values = get_daily_letter_values(
        puzzle_date,
        difficulty,
        game_key=game_key,
        seed_revision=seed_revision,
    )
    best_word = ""
    best_score = -10**9
    for word in load_word_set():
        pts = sum(values[ch] for ch in word)
        if pts > best_score or (pts == best_score and word < best_word):
            best_score = pts
            best_word = word
    return {"word": best_word, "score": best_score}


def build_daily_metadata(
    difficulty: str,
    puzzle_date: date = None,
    seed_revision: int = 0,
) -> dict:
    """Return spoiler-free metadata for starting a Cipher Score puzzle."""
    day = get_puzzle_date(puzzle_date)
    meta = DIFFICULTIES[difficulty]
    return {
        "date": day.isoformat(),
        "puzzle_number": get_puzzle_number(day),
        "seed_revision": seed_revision,
        "difficulty": difficulty,
        "difficulty_label": meta["label"],
        "range_label": meta["range_label"],
        "description": meta["description"],
        "max_attempts": MAX_ATTEMPTS,
        "word_length": WORD_LENGTH,
        "hints": get_daily_hints(day, difficulty, seed_revision=seed_revision),
    }


def evaluate_guesses(
    guesses: list,
    difficulty: str,
    puzzle_date: date = None,
    seed_revision: int = 0,
) -> dict:
    """
    Validate and score 1..5 unique guesses for today's Cipher Score puzzle.

    Individual letter values are NEVER exposed until all 5 attempts are used.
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
    values = get_daily_letter_values(day, difficulty, seed_revision=seed_revision)
    results = [{"word": w, "score": score_word(w, values)} for w in cleaned]
    total_score = sum(item["score"] for item in results)
    completed = len(cleaned) == MAX_ATTEMPTS

    response = {
        "date": day.isoformat(),
        "puzzle_number": get_puzzle_number(day),
        "seed_revision": seed_revision,
        "difficulty": difficulty,
        "difficulty_label": DIFFICULTIES[difficulty]["label"],
        "attempts_used": len(cleaned),
        "attempts_left": MAX_ATTEMPTS - len(cleaned),
        "completed": completed,
        "results": results,
        "total_score": total_score,
        "hints": get_daily_hints(day, difficulty, seed_revision=seed_revision),
    }

    if completed:
        sorted_letters = sorted(values.items(), key=lambda pair: (-pair[1], pair[0]))
        response["reveal"] = {
            "letter_values": values,
            "word_breakdowns": [
                {
                    "word": item["word"],
                    "score": item["score"],
                    "letters": [
                        {"letter": ch, "value": values[ch]} for ch in item["word"]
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
            "best_word": get_best_daily_word(day, difficulty, seed_revision=seed_revision),
        }

    return response
