"""Ticketmaster Colombia source: one concerts page, filtered to Bogotá/Medellín by the card's city."""
import re

import httpx
from selectolax.lexbor import LexborHTMLParser as HTMLParser

from conciertos.model import Event, make_id

NAME = "ticketmaster"
BASE = "https://www.ticketmaster.co/"
BOGOTA = re.compile(r"Bogot|Cota|Chía", re.I)
MEDELLIN = re.compile(r"Medell|Envigado|Poblado", re.I)


def fetch(client: httpx.Client) -> dict[str, str]:
    """One GET of the concerts page. Returns {"all": html}."""
    r = client.get(BASE + "page/CONCIERTOS")
    r.raise_for_status()
    return {"all": r.text}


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
        url = BASE + a.attributes["href"].strip().replace("../", "")
        events.append(
            Event(
                id=make_id(NAME, url, title, norm),
                source=NAME,
                city=norm,
                title=title,
                venue=f"Ver en boletería ({raw})",
                date_raw=(d.text(strip=True) if d is not None else "") or "Consultar fecha",
                url=url,
                first_seen="",
                last_seen="",
            )
        )
    return events
