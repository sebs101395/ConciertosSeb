"""La Tiquetera source: one search page per city (category 1 = concerts); the page's city is the event's city."""
import hashlib
import re
from urllib.parse import urljoin

import httpx
from selectolax.lexbor import LexborHTMLParser as HTMLParser

from conciertos.model import Event

NAME = "latiquetera"
BASE = "https://latiquetera.com"
UA = "conciertos-tracker/0.1"
CITIES = {"Medellín": "medellin", "Bogotá": "bogota"}


def fetch(client: httpx.Client) -> dict[str, str]:
    """One GET per city. Returns {city: html}."""
    out = {}
    for city, slug in CITIES.items():
        r = client.get(f"{BASE}/events/search", params={"city": slug, "category": 1}, headers={"User-Agent": UA}, timeout=20)
        r.raise_for_status()
        out[city] = r.text
    return out


def _event_id(title: str, city: str) -> str:
    clean = re.sub(r"[^a-z0-9]", "", f"{NAME}-{city}-{title}".lower())
    return hashlib.md5(clean.encode("utf-8")).hexdigest()[:16]


def parse(html: str, city: str) -> list[Event]:
    """Pure: html of one city's search page -> events for `city`."""
    events = []
    for card in HTMLParser(html).css("div.item-box-event"):
        t = card.css_first("h3.item-box-content-title")
        d = card.css_first("div.item-box-content-subtitle")
        a = card.css_first("a.item-box-bottom-action[href]")
        if t is None or a is None:
            continue
        title = t.text(strip=True)
        events.append(
            Event(
                id=_event_id(title, city),
                source=NAME,
                city=city,
                title=title,
                venue="La Tiquetera",
                date_raw=(d.text(strip=True) if d is not None else "") or "Consultar fecha",
                url=urljoin(BASE + "/", a.attributes["href"].strip()),
                first_seen="",
                last_seen="",
            )
        )
    return events
