"""Idartes agenda source (Bogotá, public arts institute): one listing page, the site's own Música facet
(/es/agenda?f[0]=ctg:69, so the filter is server-side). Keep rule: a card is kept only when its category badge
reads "Música"; count_items counts every card, so HEALTH shows `items N kept M`. The facet has no working pager
(page=1 is the language switcher), so only the first page is read. The listing has no venue and no ticket link;
the url is the Idartes event page. The <time datetime> value ends in "Z" but equals the local time shown on the card
(16:00Z <-> "4:00 pm"), so date and time are read from it as local. "Entrada libre" -> price_min 0 COP."""
import re
from urllib.parse import urljoin

import httpx
from selectolax.lexbor import LexborHTMLParser as HTMLParser

from conciertos.model import Event, make_id

NAME = "idartes"
BASE = "https://www.idartes.gov.co"
LISTING = BASE + "/es/agenda"
PARAMS = {"f[0]": "ctg:69"}  # category Música
CITY = "Bogotá"
VENUE = "Por definir"  # not in the listing
_ISO = re.compile(r"^(\d{4}-\d{2}-\d{2})T(\d{2}:\d{2})")


def fetch(client: httpx.Client) -> dict[str, str]:
    r = client.get(LISTING, params=PARAMS)
    r.raise_for_status()
    return {CITY: r.text}


def count_items(html: str) -> int:
    return len(HTMLParser(html).css("div.cajashomeeventos"))


def parse(html: str, city: str) -> list[Event]:
    """Pure: listing html -> events (Música cards only)."""
    events, seen = [], set()
    for card in HTMLParser(html).css("div.cajashomeeventos"):
        cat, a = card.css_first(".ctg-ev-24"), card.css_first(".titulo_cajashomeeventos a[href]")
        if a is None or cat is None or cat.text(strip=True).lower() not in ("música", "musica"):
            continue
        url = urljoin(BASE + "/", a.attributes["href"].strip())
        if url in seen:
            continue
        seen.add(url)
        title = a.text(strip=True)
        f = card.css_first(".fecha_cajashomeeventos")
        raw = " ".join(f.text().split()) if f is not None else ""
        t = card.css_first("time[datetime]")
        m = _ISO.match(t.attributes.get("datetime", "")) if t is not None else None
        kind = card.css_first(".tipo_cajashomeeventos")
        free = kind is not None and "libre" in kind.text().lower() or "gratis" in (kind.text().lower() if kind else "")
        img = card.css_first("img")
        src = img.attributes.get("src") if img is not None else None
        events.append(Event(
            id=make_id(NAME, url, title, city), source=NAME, city=city, title=title, venue=VENUE,
            date_raw=raw or "Consultar fecha", url=url, first_seen="", last_seen="",
            date=m.group(1) if m else None, date_status="ok" if m else "parse_failed",
            time=m.group(2) if m else None, price_min=0 if free else None, currency="COP" if free else None,
            image=urljoin(BASE + "/", src) if src else None, venue_status="not_on_page"))
    return events
