"""Ticketmaster Colombia source: one concerts page, filtered to Bogotá/Medellín by the card's city."""
import hashlib
import re

import httpx
from selectolax.lexbor import LexborHTMLParser as HTMLParser

from conciertos.model import Event

NAME = "ticketmaster"
BASE = "https://www.ticketmaster.co/"
UA = "conciertos-tracker/0.1"
BOGOTA = re.compile(r"Bogot|Cota|Chía", re.I)
MEDELLIN = re.compile(r"Medell|Envigado|Poblado", re.I)


def fetch(client: httpx.Client) -> dict[str, str]:
    """One GET of the concerts page. Returns {"all": html}."""
    r = client.get(BASE + "page/CONCIERTOS", headers={"User-Agent": UA}, timeout=20)
    r.raise_for_status()
    return {"all": r.text}


def _event_id(title: str, city: str) -> str:
    clean = re.sub(r"[^a-z0-9]", "", f"{NAME}-{city}-{title}".lower())
    return hashlib.md5(clean.encode("utf-8")).hexdigest()[:16]


def parse(html: str, city: str) -> list[Event]:
    """Pure: html -> events in Bogotá/Medellín; other cities dropped. `city` is unused (one page for all)."""
    events = []
    for card in HTMLParser(html).css("div[role=listitem].grid_element"):
        a = card.css_first("a[href]")
        t = card.css_first("h3.item_title")
        d = card.css_first("strong")
        c = card.css_first("div.details span")
        if a is None or t is None or c is None:
            continue
        raw = c.text(strip=True)
        if BOGOTA.search(raw):
            norm = "Bogotá"
        elif MEDELLIN.search(raw):
            norm = "Medellín"
        else:
            continue
        title = t.text(strip=True)
        events.append(
            Event(
                id=_event_id(title, norm),
                source=NAME,
                city=norm,
                title=title,
                venue=f"Ver en boletería ({raw})",
                date_raw=(d.text(strip=True) if d is not None else "") or "Consultar fecha",
                url=BASE + a.attributes["href"].strip().replace("../", ""),
                first_seen="",
                last_seen="",
            )
        )
    return events
