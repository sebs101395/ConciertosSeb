"""Teatro Metropolitano de Medellín source: one listing page (/programacion/eventos); no JSON-LD on the site, so
the event cards are read with selectolax. MUSIC RULE (MUSIC_TAGS): keep a card whose category tags include
Música or Ópera y Lírica (concerts, opera, classical, choirs, orchestras, recitals) and none of DROP_TAGS
(Danza y Teatro: dance/ballet/theatre). Cards with only other tags (Infantil, Humor, Academia, talks) are dropped."""
import re
from urllib.parse import urljoin

import httpx
from selectolax.lexbor import LexborHTMLParser as HTMLParser

from conciertos.model import Event, make_id

NAME = "teatrometropolitano"
BASE = "https://teatrometropolitano.com"
CITY = "Medellín"
VENUE = "Teatro Metropolitano de Medellín"
MUSIC_TAGS = {"música", "ópera y lírica"}
DROP_TAGS = {"danza y teatro"}
_MONTHS = {m: i for i, m in enumerate("ene feb mar abr may jun jul ago sep oct nov dic".split(), 1)}


def fetch(client: httpx.Client) -> dict[str, str]:
    """One GET of the listing. Returns {city: html}."""
    r = client.get(f"{BASE}/programacion/eventos")
    r.raise_for_status()
    return {CITY: r.text}


def _cards(html: str):
    return HTMLParser(html).css("article.event-card")


def count_items(html: str) -> int:
    """Listing items on the page, before the music filter (for the HEALTH `items X kept N` text)."""
    return len(_cards(html))


def _is_music(card) -> bool:
    tags = {t.text(strip=True).lower() for t in card.css(".event-card__tag")}
    return bool(tags & MUSIC_TAGS) and not tags & DROP_TAGS


def parse(html: str, city: str) -> list[Event]:
    """Pure: listing html -> music events for `city`."""
    events = []
    for card in _cards(html):
        t = card.css_first(".event-card__title")
        a = card.css_first("a.button[href]")
        if t is None or a is None or not _is_music(card):
            continue
        title = t.text(strip=True)
        d = card.css_first(".event-card__date")
        raw = d.text(strip=True) if d is not None else ""
        url = urljoin(BASE + "/", a.attributes["href"].strip())
        m = re.search(r"(\d{1,2}) (\w{3})\w*\.? (\d{4})(?: - \w{3}\.? \d{1,2} \w{3}\w*\.? \d{4})? - (\d{2}:\d{2})", raw)
        iso = None
        if m and m.group(2).lower() in _MONTHS:
            iso = f"{m.group(3)}-{_MONTHS[m.group(2).lower()]:02d}-{int(m.group(1)):02d}"
        events.append(
            Event(
                id=make_id(NAME, url, title, city),
                source=NAME,
                city=city,
                title=title,
                venue=VENUE,
                venue_status="ok",
                date_raw=raw or "Consultar fecha",
                url=url,
                first_seen="",
                last_seen="",
                date=iso,
                date_status="ok" if iso else "parse_failed",
                time=m.group(4) if iso else None,
            )
        )
    return events
