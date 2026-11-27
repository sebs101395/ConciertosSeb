"""The Event record shared by every source, the store and the notifier."""
import hashlib
import re
import unicodedata
from dataclasses import dataclass
from urllib.parse import urlsplit

DATE_STATUSES = ("ok", "not_on_page", "blocked", "parse_failed", "not_fetched")
STATUSES = ("active", "sold_out", "removed")


def make_id(source: str, url: str, title: str, city: str = "") -> str:
    """Stable id: source + url path (lowercase, no trailing slash); no path -> source|city|title."""
    path = urlsplit(url or "").path.rstrip("/").lower()
    if path:
        key = f"{source}|{path}"
    else:
        key = re.sub(r"\s+", " ", f"{source}|{city}|{title}".strip().lower())
    return hashlib.md5(key.encode("utf-8")).hexdigest()[:16]


@dataclass(frozen=True)
class Event:
    id: str
    source: str
    city: str
    title: str
    venue: str
    date_raw: str  # as the source shows it, or "Consultar fecha"
    url: str
    first_seen: str  # ISO 8601 with offset, America/Bogota
    last_seen: str  # ISO 8601 with offset, America/Bogota
    date: str | None = None  # ISO yyyy-mm-dd
    date_status: str = "not_fetched"  # one of DATE_STATUSES
    time: str | None = None
    price_min: int | None = None
    currency: str | None = None
    image: str | None = None
    status: str = "active"  # one of STATUSES
    detail_fetched: str | None = None  # ISO ts
    links: tuple[str, ...] = ()
    venue_status: str = "not_fetched"  # one of DATE_STATUSES


# --- one concert across ticket sites (T7) ---
_TITLE_FILLER = {"en", "concierto", "tour", "gira", "colombia", "live", "medellin", "bogota"}
_VENUE_FILLER = {"de", "del", "la", "el", "los", "las", "y", "the", "medellin", "bogota", "colombia"}
_VENUE_PLACEHOLDERS = ("", "por definir", "la tiquetera", "ver en boleteria")  # listing stand-ins, not venues


def _words(text: str) -> list[str]:
    ascii_ = unicodedata.normalize("NFKD", text or "").encode("ascii", "ignore").decode().lower()
    return re.findall(r"[a-z0-9]+", ascii_)


def norm_city(city: str) -> str:
    return " ".join(_words(city))


def norm_title(title: str, city: str = "") -> str:
    """Accents, case, punctuation, city words, filler words and years removed; falls back to all words."""
    title = title or ""
    bare = re.sub(r"\s*\([^()]*\)\s*$", "", title)  # trailing "(Filarmed)" when words remain
    if _words(bare):
        title = bare
    words = _words(title)
    # number markers "n°", "n.°", "nº", "no." before a number -> "n"/"no" tokens: dropped
    words = [w for i, w in enumerate(words)
             if not (w in ("n", "no") and i + 1 < len(words) and words[i + 1].isdigit())]
    drop = _TITLE_FILLER | set(_words(city))
    kept = [w for w in words if w not in drop and not re.fullmatch(r"20\d\d", w)]
    return " ".join(kept or words)


def venue_words(venue: str, city: str = "") -> frozenset[str]:
    """Significant venue words; empty for a listing placeholder (venue unknown)."""
    words = _words(venue)
    joined = " ".join(words)
    if any(joined == p or (p and joined.startswith(p + " ")) for p in _VENUE_PLACEHOLDERS):
        return frozenset()
    return frozenset(w for w in words if w not in _VENUE_FILLER and w not in set(_words(city)))


@dataclass(frozen=True)
class Link:
    """One ticket page of a concert."""
    source: str
    url: str
    price_min: int | None
    currency: str | None
    event_id: str  # Event.id of the stored link record


@dataclass(frozen=True)
class Concert:
    """Derived view: the links that sell one show (store.concerts)."""
    id: str  # Event.id of the first link
    title: str
    city: str
    date: str | None
    time: str | None
    venue: str
    first_seen: str
    last_seen: str
    links: tuple[Link, ...]
    status: str = "active"  # active | sold_out | past | removed (store.concerts)
