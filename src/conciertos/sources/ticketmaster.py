"""Ticketmaster Colombia source: one concerts page, filtered to Bogotá/Medellín by the card's city."""
import json
import re
import time
from dataclasses import replace
from datetime import datetime, timedelta

import httpx
from selectolax.lexbor import LexborHTMLParser as HTMLParser

from conciertos.model import Event, make_id

NAME = "ticketmaster"
BASE = "https://www.ticketmaster.co/"
BOGOTA = re.compile(r"Bogot|Cota|Chía", re.I)
MEDELLIN = re.compile(r"Medell|Envigado|Poblado", re.I)
REFETCH = timedelta(days=7)
MONTHS = {m: i for i, m in enumerate(
    "enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre".split(), 1)}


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


def _sold_out(ev: dict, html: str) -> bool:
    """True only on a real marker: a JSON-LD offer availability ending in SoldOut, or an embedded
    sale-buttons list (seen on a saved Don Omar Bogota page) whose every button is titled "Agotado"."""
    for o in ev.get("offers") or []:
        if isinstance(o, dict) and str(o.get("availability") or "").endswith("SoldOut"):
            return True
    for m in re.finditer(r'"buttons":(\[[^\]]*\])', html):
        try:
            titles = [str(b.get("title", "")).strip().lower() for b in json.loads(m.group(1))]
        except (ValueError, AttributeError):
            continue
        if titles and all(t == "agotado" for t in titles):
            return True
    return False


def parse_detail(html: str) -> dict:
    """Pure: detail html -> venue, date (ISO|None), time, date_raw, price_min, currency, image, statuses, status (sold_out|active).
    No JSON-LD Event block -> blocked (the 'actividad sospechosa' text is in every page, never a signal).
    Date comes from embedded startDateString (local time); JSON-LD startDate is UTC and unused."""
    page = HTMLParser(html)
    ev = None
    for n in page.css("script[type='application/ld+json']"):
        try:
            data = json.loads(n.text())
        except ValueError:
            continue
        if isinstance(data, dict) and data.get("@type") == "Event":
            ev = data
            break
    out = {"venue": None, "date": None, "time": None, "date_raw": None, "price_min": None,
           "currency": "COP", "image": None, "date_status": "blocked", "venue_status": "blocked",
           "status": "active"}
    if ev is None:
        return out
    out["status"] = "sold_out" if _sold_out(ev, html) else "active"
    loc = ev.get("location") or {}
    name = (loc.get("name") or "").strip()
    city = ((loc.get("address") or {}).get("addressLocality") or "").strip()
    if name:
        out["venue"] = f"{name}, {city}" if city else name
        out["venue_status"] = "ok"
    else:
        out["venue_status"] = "not_on_page"
    d = page.css_first("meta[name=description]")
    out["date_raw"] = d.attributes.get("content") if d is not None else None
    im = page.css_first("meta[property='og:image']")
    out["image"] = im.attributes.get("content") if im is not None else None
    prices = [o["price"] for o in ev.get("offers") or [] if isinstance(o, dict) and o.get("price") is not None]
    out["price_min"] = int(min(prices)) if prices else None
    m = re.search(r'"startDateString"\s*:\s*"(\d{1,2}) de ([a-záéíóú]+) de (\d{4}) a las (\d{1,2}):(\d{2})"', html, re.I)
    out["date_status"] = "not_on_page"
    if m:
        month = MONTHS.get(m.group(2).lower())
        try:
            if not month:
                raise ValueError
            out["date"] = datetime(int(m.group(3)), month, int(m.group(1))).date().isoformat()
            out["time"] = f"{int(m.group(4)):02d}:{m.group(5)}"
            out["date_status"] = "ok"
        except ValueError:
            out["date_status"] = "parse_failed"
    return out


_DETAIL = ("date", "date_status", "date_raw", "time", "price_min", "currency", "image",
           "detail_fetched", "venue", "venue_status", "status")


def enrich(events: list[Event], previous: dict, client: httpx.Client, now_iso: str,
           sleep=time.sleep) -> list[Event]:
    """Add detail fields. GET a detail page only when prev is missing, never fetched or >7 days old;
    otherwise copy the cached fields. Errors become blocked, never raise."""
    now, out, fetched = datetime.fromisoformat(now_iso), [], False
    for e in events:
        prev = previous.get(e.id)
        try:
            fresh = bool(prev is not None and prev.detail_fetched
                         and now - datetime.fromisoformat(prev.detail_fetched) <= REFETCH)
        except ValueError:
            fresh = False
        if fresh:
            out.append(replace(e, **{k: getattr(prev, k) for k in _DETAIL}))
            continue
        if fetched:
            sleep(2)
        fetched = True
        try:
            r = client.get(e.url)
            r.raise_for_status()
            d = parse_detail(r.text)
        except Exception:
            out.append(_keep(e, prev))
            continue
        if d["venue_status"] == "blocked":
            out.append(_keep(e, prev))
            continue
        venue = d.pop("venue") or e.venue
        date_raw = d.pop("date_raw") or e.date_raw
        out.append(replace(e, venue=venue, date_raw=date_raw, detail_fetched=now_iso, **d))
    return out


def _keep(e: Event, prev) -> Event:
    """Fetch blocked/failed: keep the last good detail if any, else mark blocked; detail_fetched stays unset."""
    if prev is not None and prev.detail_fetched:
        return replace(e, **{k: getattr(prev, k) for k in _DETAIL})
    return replace(e, date_status="blocked", venue_status="blocked")
