"""TuBoleta source: one search page per city (category 26838, conciertos)."""
import hashlib
import re
import time

import httpx
from selectolax.lexbor import LexborHTMLParser as HTMLParser

from conciertos.model import Event

NAME = "tuboleta"
CITIES = {"Medellín": 12030, "Bogotá": 12012}
BASE = "https://www.tuboleta.com"
UA = "conciertos-tracker/0.1"


def fetch(client: httpx.Client) -> dict[str, str]:
    """GET each city's search page, 2 s apart. Returns {city: html}."""
    out = {}
    for i, (city, cid) in enumerate(CITIES.items()):
        if i:
            time.sleep(2)
        r = client.get(
            f"{BASE}/es/resultados-de-busqueda?ciudades={cid}&categorias=26838",
            headers={"User-Agent": UA},
            timeout=20,
        )
        r.raise_for_status()
        out[city] = r.text
    return out


def _event_id(title: str, city: str) -> str:
    clean = re.sub(r"[^a-z0-9]", "", f"{NAME}-{city}-{title}".lower())
    return hashlib.md5(clean.encode("utf-8")).hexdigest()[:16]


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
        events.append(
            Event(
                id=_event_id(title, city),
                source=NAME,
                city=city,
                title=title,
                venue=venue or "Por definir",
                date_raw=date or "Consultar fecha",
                url=BASE + card.attributes["href"].strip(),
                first_seen="",
                last_seen="",
            )
        )
    return events
