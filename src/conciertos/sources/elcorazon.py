"""El Corazón de Bogotá (Movistar Arena) source: one listing page, Bogotá only (the new domain; movistararena.co is
never fetched). The listing card gives title, url and a Spanish date; the detail page gives the show time and the
JSON-LD Event (venue, image, offer). A detail page without JSON-LD Event counts as blocked (C0002)."""
import json
import re
import time
from dataclasses import replace
from datetime import datetime, timedelta
from urllib.parse import urljoin

import httpx
from selectolax.lexbor import LexborHTMLParser as HTMLParser

from conciertos.model import Event, make_id

NAME = "elcorazon"
BASE = "https://elcorazondebogota.com"
LISTING = BASE + "/eventos/"
CITY = "Bogotá"
VENUE = "Movistar Arena"
REFETCH = timedelta(days=7)
_MONTHS = {m: i for i, m in enumerate(
    "enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre".split(), 1)}
_DATE = re.compile(r"(\d{1,2})\s+([a-záéíóú]+)\s*(?:de|-)?\s*(\d{4})", re.I)
_TIME = re.compile(r"(\d{1,2}):(\d{2})\s*([ap])\.?m", re.I)
_DETAIL = ("date", "date_status", "time", "price_min", "currency", "image", "detail_fetched", "venue", "status")


def fetch(client: httpx.Client) -> dict[str, str]:
    r = client.get(LISTING)
    r.raise_for_status()
    return {CITY: r.text}


def _iso(text: str) -> str | None:
    m = _DATE.search(text or "")
    if not m or m.group(2).lower() not in _MONTHS:
        return None
    return f"{m.group(3)}-{_MONTHS[m.group(2).lower()]:02d}-{int(m.group(1)):02d}"


def parse(html: str, city: str) -> list[Event]:
    """Pure: listing html -> events (date from the card when it reads; time comes from the detail page)."""
    events, seen = [], set()
    for card in HTMLParser(html).css("div.evento"):
        a, h = card.css_first("a[href]"), card.css_first(".evento-title-date h3")
        if a is None or h is None:
            continue
        url = urljoin(BASE + "/", a.attributes["href"].strip())
        if url in seen:
            continue
        seen.add(url)
        title = h.text(strip=True)
        d = card.css_first(".evento-title-date span")
        raw = d.text(strip=True) if d is not None else ""
        iso = _iso(raw)
        img = card.css_first("img")
        events.append(Event(
            id=make_id(NAME, url, title, city), source=NAME, city=city, title=title, venue=VENUE,
            date_raw=raw or "Consultar fecha", url=url, first_seen="", last_seen="",
            date=iso, date_status="ok" if iso else "parse_failed",
            image=(img.attributes.get("src") if img is not None else None) or None))
    return events


def _jsonld_event(page) -> dict | None:
    for s in page.css('script[type="application/ld+json"]'):
        try:
            data = json.loads(s.text())
        except ValueError:
            continue
        for item in (data if isinstance(data, list) else [data]):
            if isinstance(item, dict) and item.get("@type") == "Event":
                return item
    return None


def parse_detail(html: str) -> dict:
    """Detail page -> fields to merge. Raises ValueError when the JSON-LD Event is absent (blocked page)."""
    page = HTMLParser(html)
    ev = _jsonld_event(page)
    if ev is None:
        raise ValueError("no JSON-LD Event")
    out: dict = {"venue": None, "image": None, "price_min": None, "currency": None, "time": None}
    place = ev.get("location") or {}
    out["venue"] = (place.get("name") if isinstance(place, dict) else None) or None
    img = ev.get("image")
    out["image"] = (img[0] if isinstance(img, list) and img else img) or None
    # the visible date wins (the JSON-LD startDate is a day early on this site)
    d = page.css_first("p.single-event-hero__date")
    iso = _iso(d.text()) if d is not None else None
    if iso is None:
        iso = (str(ev.get("startDate") or "")[:10]) or None
    out["date"], out["date_status"] = (iso, "ok") if iso else (None, "not_on_page")
    for item in page.css(".single-event-hero__schedule-item"):
        t = item.text(strip=True)
        m = _TIME.search(t)
        if m and "show" in t.lower():
            h = int(m.group(1)) % 12 + (12 if m.group(3).lower() == "p" else 0)
            out["time"] = f"{h:02d}:{m.group(2)}"
    meta = page.css_first('meta[name="description"]')
    p = re.search(r"desde\s*\$\s*([\d.]+)", meta.attributes.get("content", "") if meta else "", re.I)
    if p:
        out["price_min"], out["currency"] = int(p.group(1).replace(".", "")), "COP"
    offer = ev.get("offers")
    if isinstance(offer, dict) and "SoldOut" in str(offer.get("availability", "")):
        out["status"] = "sold_out"
    return out


def enrich(events: list[Event], previous: dict, client: httpx.Client, now_iso: str,
           sleep=time.sleep) -> list[Event]:
    """GET a detail page only when never detailed or detailed more than 7 days ago; otherwise copy the cached
    fields. Errors become date_status, never raise."""
    now, out = datetime.fromisoformat(now_iso), []
    for e in events:
        prev = previous.get(e.id)
        try:
            fresh = prev is not None and prev.detail_fetched and \
                now - datetime.fromisoformat(prev.detail_fetched) <= REFETCH
        except ValueError:
            fresh = False
        if fresh:
            c = replace(e, **{k: getattr(prev, k) for k in _DETAIL})
            out.append(replace(c, venue_status="ok" if c.venue else "not_on_page"))
            continue
        try:
            r = client.get(e.url)
            r.raise_for_status()
            text = r.text
        except Exception:
            out.append(_keep(e, prev, "blocked"))
            continue
        try:
            d = parse_detail(text)
        except Exception:
            out.append(_keep(e, prev, "parse_failed"))
            continue
        venue = d.pop("venue") or e.venue
        out.append(replace(e, venue=venue, venue_status="ok" if venue else "not_on_page", detail_fetched=now_iso, **{**{"date": e.date, "date_status": e.date_status}, **d}))
    return out


def _keep(e: Event, prev, status: str) -> Event:
    """Fetch failed: keep the last good detail if any, else mark the status; detail_fetched stays unset."""
    if prev is not None and prev.date:
        return replace(e, **{k: getattr(prev, k) for k in _DETAIL})
    return replace(e, date_status=status) if e.date is None else e
