"""Plaza Mayor Medellín source: the WordPress The Events Calendar JSON (/wp-json/tribe/events/v1/events), no key.
The venue field of the API is empty, so every event gets the fixed venue "Plaza Mayor" (venue_status "ok").
MUSIC RULE (is_music): keep an event when any category name or slug contains concierto, musica or music
(case and accent insensitive), or its title matches concierto|concert|en vivo|tour|festival musical (word start).
Everything else (fairs, expos, comic con, bazaars) is dropped; HEALTH shows `items X kept N`."""
import html
import json
import re
import unicodedata
from datetime import date

import httpx

from conciertos.model import Event, make_id

NAME = "plazamayor"
API = "https://plazamayor.com.co/wp-json/tribe/events/v1/events"
CITY = "Medellín"
VENUE = "Plaza Mayor"
MAX_PAGES = 10
_CAT = re.compile(r"concierto|musica|music")
_TITLE = re.compile(r"\b(concierto|concert|en vivo|tour|festival musical)")


def _norm(s: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", s.lower()) if unicodedata.category(c) != "Mn")


def fetch(client: httpx.Client) -> dict[str, str]:
    """GET the events from today on, following next_rest_url (max MAX_PAGES). Returns {city: json text}."""
    url, params, events = API, {"start_date": date.today().isoformat(), "per_page": 50}, []
    for _ in range(MAX_PAGES):
        r = client.get(url, params=params)
        r.raise_for_status()
        data = r.json()
        events += data.get("events", [])
        url, params = data.get("next_rest_url"), None
        if not url:
            break
    return {CITY: json.dumps({"events": events})}


def _events(text: str) -> list[dict]:
    return json.loads(text).get("events", [])


def count_items(text: str) -> int:
    """Events returned, before the music filter (for the HEALTH `items X kept N` text)."""
    return len(_events(text))


def is_music(ev: dict) -> bool:
    cats = " ".join(f"{c.get('name', '')} {c.get('slug', '')}" for c in ev.get("categories") or [])
    return bool(_CAT.search(_norm(cats)) or _TITLE.search(_norm(html.unescape(ev.get("title", "")))))


def _price(cost) -> int | None:
    digits = re.sub(r"\D", "", str(cost or "").split(",")[0].replace(".", ""))
    return int(digits) if digits else None


def parse(text: str, city: str) -> list[Event]:
    """Pure: API json -> music events for `city`."""
    out = []
    for ev in _events(text):
        url, title = ev.get("url") or "", html.unescape(ev.get("title") or "").strip()
        if not url or not title or not is_music(ev):
            continue
        start = ev.get("start_date") or ""
        m = re.match(r"(\d{4}-\d{2}-\d{2})(?: (\d{2}:\d{2}))?", start)
        price = _price(ev.get("cost"))
        out.append(
            Event(
                id=make_id(NAME, url, title, city),
                source=NAME,
                city=city,
                title=title,
                venue=VENUE,
                date_raw=start or "Consultar fecha",
                url=url,
                first_seen="",
                last_seen="",
                date=m.group(1) if m else None,
                date_status="ok" if m else "parse_failed",
                time=m.group(2) if m else None,
                price_min=price,
                currency="COP" if price else None,
                venue_status="ok",
            )
        )
    return out
