"""Safe Markdown rendering, Pygments syntax highlighting, and reading-time estimation."""
import math
import re

import markdown
import nh3

ALLOWED_TAGS = {
    "a",
    "blockquote",
    "br",
    "code",
    "del",
    "div",
    "em",
    "h2",
    "h3",
    "h4",
    "h5",
    "h6",
    "hr",
    "img",
    "li",
    "ol",
    "p",
    "pre",
    "span",
    "strong",
    "table",
    "tbody",
    "td",
    "th",
    "thead",
    "tr",
    "ul",
}

ALLOWED_ATTRIBUTES = {
    "a": {"href", "title"},
    "code": {"class"},
    "div": {"class"},
    "img": {"src", "alt", "title"},
    "pre": {"class"},
    "span": {"class"},
    "td": {"colspan", "rowspan"},
    "th": {"colspan", "rowspan"},
}

URL_SCHEMES = {"http", "https", "mailto"}

_WORD_RE = re.compile(r"\b\w+\b")


def render_markdown(raw_text: str) -> str:
    """Render Markdown with fenced code highlighting and strict XSS sanitization."""
    if not raw_text:
        return ""

    raw_html = markdown.markdown(
        raw_text,
        extensions=[
            "fenced_code",
            "codehilite",
            "tables",
            "sane_lists",
            "smarty",
        ],
        extension_configs={
            "codehilite": {
                "css_class": "codehilite",
                "guess_lang": False,
                "use_pygments": True,
            }
        },
    )
    return nh3.clean(
        raw_html,
        tags=ALLOWED_TAGS,
        attributes=ALLOWED_ATTRIBUTES,
        url_schemes=URL_SCHEMES,
        link_rel="noopener noreferrer",
    )


def estimate_reading_time(raw_text: str, *, words_per_minute: int = 200) -> int:
    """Return estimated reading time in whole minutes (minimum 1)."""
    words = len(_WORD_RE.findall(raw_text or ""))
    return max(1, math.ceil(words / max(1, words_per_minute)))
