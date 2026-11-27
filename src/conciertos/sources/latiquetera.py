"""La Tiquetera source: one search page per city (category 1 = concerts). The event's own town (card tag, then
JSON-LD address) decides its city; events outside Medellín and Bogotá (e.g. Chía on the Bogotá page) are dropped."""
import json
import re
import time
from dataclasses import replace
from datetime import datetime, timedelta
from urllib.parse import urljoin

import httpx
from selectolax.lexbor import LexborHTMLParser as HTMLParser

from conciertos.model import Event, make_id, norm_city

NAME = "latiquetera"
BASE = "https://latiquetera.com"
CITIES = {"Medellín": "medellin", "Bogotá": "bogota"}
REFETCH = timedelta(days=7)
_KNOWN = {norm_city(c): c for c in CITIES}
# towns around Bogotá and Medellín that La Tiquetera lists under those cities; a title naming one is out of scope
_OTHER_TOWNS = ("chia", "cajica", "zipaquira", "sopo", "cota", "tocancipa", "tenjo", "tabio", "la calera", "funza",
                "mosquera", "madrid", "soacha", "facatativa", "girardot", "fusagasuga", "envigado", "itagui",
                "sabaneta", "bello", "rionegro", "la estrella", "caldas", "copacabana", "girardota", "guatape",
                "la ceja", "el retiro", "marinilla", "santa fe de antioquia")


def town_city(town: str | None) -> str | None:
    """'Chía, CDN' / 'Medellín' -> our city name, '' for another town, None when no town is given."""
    t = norm_city((town or "").split(",")[0])
    if not t:
        return None
    return _KNOWN.get(t, "")


def title_other_town(title: str) -> bool:
    """True when the title names a town outside Medellín and Bogotá ('Sociedad Sinónima en Chía')."""
    t = f" {norm_city(title)} "
    return any(f" {w} " in t for w in _OTHER_TOWNS)


def fetch(client: httpx.Client) -> dict[str, str]:
    """One GET per city. Returns {city: html}."""
    out = {}
    for city, slug in CITIES.items():
        r = client.get(f"{BASE}/events/search", params={"city": slug, "category": 1})
        r.raise_for_status()
        out[city] = r.text
    return out


def parse(html: str, city: str) -> list[Event]:
    """Pure: html of one city's search page -> events for `city`."""
    events = []
    for card in HTMLParser(html).css("div.item-box-event"):
        t = card.css_first("h3.item-box-content-title")
        d = card.css_first("div.item-box-content-subtitle")
        a = card.css_first("a.item-box-bottom-action[href]")
        if t is None or a is None:
            continue
        title = t.text(strip=True)
        tag = card.css_first("div.item-box-tags span")
        own = town_city(tag.text(strip=True) if tag is not None else None)
        if own == "" or title_other_town(title):
            continue  # the card or the title names another town
        url = urljoin(BASE + "/", a.attributes["href"].strip())
        events.append(
            Event(
                id=make_id(NAME, url, title, own or city),
                source=NAME,
                city=own or city,
                title=title,
                venue="La Tiquetera",
                date_raw=(d.text(strip=True) if d is not None else "") or "Consultar fecha",
                url=url,
                first_seen="",
                last_seen="",
            )
        )
    return events


def _jsonld_event(page: HTMLParser) -> dict | None:
    """First JSON-LD object of @type Event, else None."""
    for n in page.css('script[type="application/ld+json"]'):
        try:
            data = json.loads(n.text())
        except ValueError:
            continue
        for o in data if isinstance(data, list) else [data]:
            if isinstance(o, dict) and o.get("@type") == "Event":
                return o
    return None


def parse_detail(html: str) -> dict:
    """Pure: detail html -> date (ISO|None), time, venue, price_min, currency, image, date_status, status.
    Date and time are the JSON-LD startDate as written (local, -05:00 offset ignored). town: addressLocality,
    else the last comma part of streetAddress when it has no digits, else None."""
    page = HTMLParser(html)
    out = {"date": None, "time": None, "venue": None, "town": None, "price_min": None, "currency": "COP",
           "image": None, "date_status": "parse_failed", "status": "active"}
    ev = _jsonld_event(page)
    if ev is not None:
        m = re.match(r"(\d{4}-\d{2}-\d{2})T(\d{2}:\d{2})", str(ev.get("startDate", "")))
        if m:
            out["date"], out["time"], out["date_status"] = m.group(1), m.group(2), "ok"
        loc = ev.get("location")
        out["venue"] = (loc.get("name") or None) if isinstance(loc, dict) else None
        addr = loc.get("address") if isinstance(loc, dict) else None
        if isinstance(addr, dict):
            street = str(addr.get("streetAddress") or "")
            town = str(addr.get("addressLocality") or (street.rsplit(",", 1)[-1] if "," in street else ""))
            out["town"] = town.strip() if town.strip() and not re.search(r"\d", town) else None
        img = ev.get("image")
        out["image"] = (img[0] if isinstance(img, list) and img else img) or None
    # tiers whose name cell says "Finalizado" are past (not sold-out, not buyable): skip them
    prices = [int(x.replace(".", "")) for tr in page.css("tr")
              if (c := tr.css_first("td")) is not None and "Finalizado" not in c.text()
              for td in tr.css("td")
              for x in re.findall(r"=\s*COP\s*\$\s*([\d.]+)", td.text())]
    if not prices:
        c = page.css_first("p.event-cheapest-ticket")
        prices = [int(x.replace(".", "")) for x in re.findall(r"\$\s*([\d.]+)", c.text())] if c else []
    out["price_min"] = min(prices) if prices else None
    blocks = page.css("div.event-start-purchase")
    if blocks and all(b.css_first("a.event-date-sold-out") is not None for b in blocks):
        out["status"] = "sold_out"
    return out


def organizer_link(html: str) -> str | None:
    """Organizer page (no JSON-LD Event): href of its first event card, else None."""
    page = HTMLParser(html)
    if _jsonld_event(page) is not None:
        return None
    a = page.css_first('a.cover[href*="/events/view/"]')
    return urljoin(BASE + "/", a.attributes["href"].strip()) if a is not None else None


_DETAIL = ("date", "date_status", "time", "price_min", "currency", "image", "detail_fetched", "venue", "status")


def enrich(events: list[Event], previous: dict, client: httpx.Client, now_iso: str,
           sleep=time.sleep) -> list[Event]:
    """Add detail fields. GET a detail page only when prev is missing, never fetched or >7 days old;
    otherwise copy the cached fields. An organizer page costs one extra GET (its first event).
    Errors become date_status, never raise. An event whose detail address names another town is dropped."""
    now, out, fetched = datetime.fromisoformat(now_iso), [], False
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
        if fetched:
            sleep(2)
        fetched = True
        try:
            r = client.get(e.url)
            r.raise_for_status()
            text, link = r.text, organizer_link(r.text)
            if link:
                sleep(2)
                r = client.get(link)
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
        if town_city(d.pop("town")) not in (None, e.city):
            continue  # the detail page places it in another town: not stored
        venue = d.pop("venue") or e.venue
        out.append(replace(e, venue=venue, venue_status="ok" if venue else "not_on_page", detail_fetched=now_iso, **d))
    return out


def _keep(e: Event, prev, status: str) -> Event:
    """Fetch failed: keep the last good detail if any, else mark the status; detail_fetched stays unset."""
    if prev is not None and prev.date:
        return replace(e, **{k: getattr(prev, k) for k in _DETAIL})
    return replace(e, date_status=status)
