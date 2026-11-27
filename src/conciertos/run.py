"""One run: fetch and parse each source, merge into data/events.json, print HEALTH lines."""
from pathlib import Path

import httpx

from conciertos import store
from conciertos.http import make_client
from conciertos.sources import latiquetera, ticketmaster, tuboleta

SOURCES = (tuboleta, ticketmaster, latiquetera)
DATA = Path("data/events.json")
LEGACY = Path("Conciertos/history.json")


def scrape(mod, client: httpx.Client, previous: dict | None = None, now: str | None = None) -> tuple[list | None, dict]:
    """(events or None on FAIL, health record). 0 results counts as FAIL."""
    try:
        pages = mod.fetch(client)
        found = [e for city, html in pages.items() for e in mod.parse(html, city)]
    except Exception as exc:
        error = " ".join(f"{type(exc).__name__}: {exc}".split())[:120]
        return None, {"source": mod.NAME, "status": "FAIL", "count": 0, "error": error}
    found = list({e.id: e for e in reversed(found)}.values())[::-1]  # de-dup by id, first wins
    if not found:
        return None, {"source": mod.NAME, "status": "FAIL", "count": 0, "error": "0 results"}
    if hasattr(mod, "enrich"):
        found = mod.enrich(found, previous or {}, client, now or store.now_iso())
    return found, {"source": mod.NAME, "status": "OK", "count": len(found), "error": ""}


def health_line(h: dict) -> str:
    line = f"HEALTH {h['source']} {h['status']} {h['count']}"
    return line + (f" {h['error']}" if h["status"] == "FAIL" else "")


def run(source: str | None = None, data: Path = DATA, legacy: Path = LEGACY, client=None):
    """Returns (exit code, new events). Exit 0 when at least one source is OK."""
    mods = [m for m in SOURCES if source is None or m.NAME == source]
    if not mods:
        print(f"unknown source: {source}")
        return 2, []
    prev = store.load(data)
    own = client is None
    client = client or make_client()
    results, health = {}, []
    by_id = {e.id: e for e in prev["events"]} if prev else {}
    try:
        for mod in mods:
            found, h = scrape(mod, client, by_id)
            results[mod.NAME] = found
            health.append(h)
            print(health_line(h))
    finally:
        if own:
            client.close()
    now = store.now_iso()
    events, new = store.merge(
        prev["events"] if prev else None, results, now, store.load_legacy_first_seen(legacy) if prev is None else None
    )
    if prev and source:  # keep other sources' last health records
        health = [h for h in prev.get("health", []) if h["source"] not in results] + health
    store.save(data, events, sorted(health, key=lambda h: h["source"]), now)
    parsed = sum(len(found) for found in results.values() if found)
    cs = store.concerts(events)
    stored, removed = len(cs), sum(c.status == "removed" for c in cs)
    print(f"COUNTS parsed {parsed} links {len(events)} stored {stored} merged {len(events) - stored} removed {removed}")
    return (0 if any(h["status"] == "OK" for h in health if h["source"] in results) else 1), new
