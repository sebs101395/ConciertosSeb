"""TuBoleta source: one search page per city (category 26838, conciertos)."""

import httpx
from selectolax.lexbor import LexborHTMLParser as HTMLParser

from conciertos.model import Event, make_id

NAME = "tuboleta"
CITIES = {"Medellín": 12030, "Bogotá": 12012}
BASE = "https://www.tuboleta.com"


def fetch(client: httpx.Client) -> dict[str, str]:
    """GET each city's search page, Returns {city: html}."""
    out = {}
    for city, cid in CITIES.items():
        r = client.get(
            f"{BASE}/es/resultados-de-busqueda?ciudades={cid}&categorias=26838")
        r.raise_for_status()
        out[city] = r.text
    return out


def parse(html: str, city: str) -> list[Event]:
    """Pure: html -> events. A queue/bot page has no cards -> []."""
    events = []
    for card in HTMLParser(html).css("a.content-link-container[href]"):
        t = card.css_first("div.fs-8.fs-md-7.text-uppercase.fw-bold.mb-1 > span")
        v = card.css_first("div.fs-8.fs-md-7.text-grey > span")
        if t is None or v is None:
            continue
        title, venue = t.text(strip=True), v.text(strip=True)
        d = card.css_first("span.fs-7.fw-bold.d-block.d-md-none")
        date = d.text(strip=True) if d is not None else ""
        url = BASE + card.attributes["href"].strip()
        events.append(
            Event(
                id=make_id(NAME, url, title, city),
                source=NAME,
                city=city,
                title=title,
                venue=venue or "Por definir",
                date_raw=date or "Consultar fecha",
                url=url,
                first_seen="",
                last_seen="",
            )
        )
    return events
