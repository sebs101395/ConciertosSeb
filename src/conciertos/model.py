"""The Event record shared by every source, the store and the notifier."""
import hashlib
import re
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
