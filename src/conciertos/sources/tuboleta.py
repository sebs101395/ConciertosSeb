"""TuBoleta source: one search page per city (category 26838, conciertos)."""

import re
import time
from dataclasses import replace
from datetime import datetime, timedelta

import httpx
from selectolax.lexbor import LexborHTMLParser as HTMLParser

from conciertos.model import Event, make_id

NAME = "tuboleta"
CITIES = {"Medellín": 12030, "Bogotá": 12012}
BASE = "https://www.tuboleta.com"
REFETCH = timedelta(days=7)
MONTHS = {m: i for i, m in enumerate(
    "enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre".split(), 1)}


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
        url = BASE + card.attributes["href"].strip()
        events.append(
            Event(
                id=make_id(NAME, url, title, city),
                source=NAME,
                city=city,
                title=title,
                venue=venue or "Por definir",
                date_raw="Consultar fecha",  # listing slot is not the date (T2)
                date_status="not_fetched",
                url=url,
                first_seen="",
                last_seen="",
            )
        )
    return events


def _label(page: HTMLParser, name: str) -> str | None:
    """Value of a 'Name:' paragraph in div.field--name-field-text, else None."""
    for n in page.css("div.field--name-field-text"):
        m = re.match(rf"\s*{name}:\s*(.+)", n.text(), re.S)
        if m and m.group(1).strip():
            return " ".join(m.group(1).split())
    return None


def parse_detail(html: str) -> dict:
    """Pure: detail html -> date (ISO|None), time, venue, price_min, currency, image, date_status.
    JSON-LD startDate gives the year only (its 07:00 is a placeholder); day/month come from 'Fecha:'."""
    page = HTMLParser(html)
    out = {"date": None, "time": None, "venue": _label(page, "Lugar"), "price_min": None,
           "currency": "COP", "image": None, "date_status": "not_on_page"}
    ld = re.search(r'"startDate"\s*:\s*"(\d{4})-', html)
    img = re.search(r'"image"\s*:\s*\{[^}]*?"url"\s*:\s*"([^"]+)"', html)
    out["image"] = img.group(1).replace("\\/", "/") if img else None
    fecha = _label(page, "Fecha")
    if fecha:
        m = re.search(r"(\d{1,2})\s+de\s+([a-záéíóú]+)", fecha, re.I)
        month = MONTHS.get(m.group(2).lower()) if m else None
        try:
            if not (ld and month):
                raise ValueError
            out["date"] = datetime(int(ld.group(1)), month, int(m.group(1))).date().isoformat()
            out["date_status"] = "ok"
        except ValueError:
            out["date_status"] = "parse_failed"
    hora = _label(page, "Hora")
    m = re.search(r"(\d{1,2}):(\d{2})\s*([ap])\.?\s*m", hora or "", re.I)
    if m and out["date_status"] == "ok":
        h = int(m.group(1)) % 12 + (12 if m.group(3).lower() == "p" else 0)
        out["time"] = f"{h:02d}:{m.group(2)}"
    prices = []
    for row in page.css("table.table tbody tr"):
        span = row.css_first("td span")
        if row.css_first("th") is None or span is None:
            continue
        nums = [int(x.replace(".", "")) for x in re.findall(r"\$\s*([\d.]+)", span.text())]
        if nums:
            prices.append(sum(nums))
    out["price_min"] = min(prices) if prices else None
    return out


_DETAIL = ("date", "date_status", "time", "price_min", "currency", "image", "detail_fetched", "venue")


def enrich(events: list[Event], previous: dict, client: httpx.Client, now_iso: str,
           sleep=time.sleep) -> list[Event]:
    """Add detail fields. GET a detail page only when prev is missing, never fetched or >7 days old;
    otherwise copy the cached fields. Errors become date_status, never raise."""
    now, out, fetched = datetime.fromisoformat(now_iso), [], False
    for e in events:
        prev = previous.get(e.id)
        try:
            fresh = prev is not None and prev.detail_fetched and                 now - datetime.fromisoformat(prev.detail_fetched) <= REFETCH
        except ValueError:
            fresh = False
        if fresh:
            c = replace(e, **{k: getattr(prev, k) for k in _DETAIL})
            out.append(replace(c, venue_status="ok" if c.venue else "not_on_page"))
            continue
        if fetched:
            sleep(2)
        fetched = True
        try:
            r = client.get(e.url)
            r.raise_for_status()
        except Exception:
            out.append(_keep(e, prev, "blocked"))
            continue
        try:
            d = parse_detail(r.text)
        except Exception:
            out.append(_keep(e, prev, "parse_failed"))
            continue
        venue = d.pop("venue") or e.venue
        out.append(replace(e, venue=venue, venue_status="ok" if venue else "not_on_page", detail_fetched=now_iso, **d))
    return out


def _keep(e: Event, prev, status: str) -> Event:
    """Fetch failed: keep the last good detail if any, else mark the status; detail_fetched stays unset."""
    if prev is not None and prev.date:
        return replace(e, **{k: getattr(prev, k) for k in _DETAIL})
    return replace(e, date_status=status)
