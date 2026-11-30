"""One run: fetch and parse each source, merge into data/events.json, print HEALTH lines."""
import importlib
import pkgutil
import tomllib
from pathlib import Path

import httpx

from conciertos import store
from conciertos.http import make_client
from conciertos import sources as sources_pkg

CONFIG = Path("sources.toml")
DATA = Path("data/events.json")
LEGACY = Path("data/legacy_history.json")


class RegistryError(Exception):
    pass


def registry(config: Path = CONFIG) -> list[tuple]:
    """The one source registry: [(module, enabled)] in sources.toml order. The file and the modules in
    conciertos/sources/ must name the same sources, else RegistryError naming both sides."""
    try:
        table = tomllib.loads(config.read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise RegistryError(f"{config} not found: it needs one `name = true|false` line per source module")
    names = {m.name for m in pkgutil.iter_modules(sources_pkg.__path__)}
    bad = sorted(k for k, v in table.items() if not isinstance(v, bool))
    unknown, missing = sorted(set(table) - names), sorted(names - set(table))
    if bad or unknown or missing:
        raise RegistryError(
            f"{config} does not match src/conciertos/sources/: in file with no module: {unknown or '-'}; "
            f"modules missing from file: {missing or '-'}" + (f"; not true/false: {bad}" if bad else "")
        )
    return [(importlib.import_module(f"conciertos.sources.{k}"), v) for k, v in table.items()]


def unique_counts(cs, names) -> dict[str, int]:
    """Per source: concerts not removed whose every link is from that source."""
    out = {n: 0 for n in names}
    for c in cs:
        srcs = {link.source for link in c.links}
        if c.status != "removed" and len(srcs) == 1:
            (src,) = srcs
            out[src] = out.get(src, 0) + 1
    return out


def scrape(mod, client: httpx.Client, previous: dict | None = None, now: str | None = None) -> tuple[list | None, dict]:
    """(events or None on FAIL, health record). 0 results counts as FAIL."""
    try:
        pages = mod.fetch(client)
        found = [e for city, html in pages.items() for e in mod.parse(html, city)]
    except Exception as exc:
        error = " ".join(f"{type(exc).__name__}: {exc}".split())[:120]
        return None, {"source": mod.NAME, "status": "FAIL", "count": 0, "error": error}
    found = list({e.id: e for e in reversed(found)}.values())[::-1]  # de-dup by id, first wins
    items = sum(map(mod.count_items, pages.values())) if hasattr(mod, "count_items") else None
    if not found and not items:
        return None, {"source": mod.NAME, "status": "FAIL", "count": 0, "error": "0 results"}
    if not found:  # listing returned items, none passed the music filter: healthy, nothing to enrich
        return [], {"source": mod.NAME, "status": "OK", "count": 0, "error": f"items {items} kept 0"}
    if hasattr(mod, "enrich"):
        found = mod.enrich(found, previous or {}, client, now or store.now_iso())
    note = f"items {items} kept {len(found)}" if items is not None else ""
    return found, {"source": mod.NAME, "status": "OK", "count": len(found), "error": note}


def health_line(h: dict) -> str:
    line = f"HEALTH {h['source']} {h['status']} {h['count']}"
    return line + (f" {h['error']}" if h["status"] == "FAIL" or h["error"] else "")


def run(source: str | None = None, data: Path = DATA, legacy: Path = LEGACY, client=None, config: Path = CONFIG,
        health_out: list | None = None):
    """Returns (exit code, new events). Exit 0 when at least one source is OK. A source off in sources.toml
    prints HEALTH <name> OFF and stays out of results (its links unchanged); --source runs it anyway.
    health_out, when given, is extended with this run's own health records (scheduled.py feeds the monitor)."""
    try:
        reg = registry(config)
    except RegistryError as exc:
        print(exc)
        return 2, []
    if source is not None and source not in {m.NAME for m, _ in reg}:
        print(f"unknown source: {source}")
        return 2, []
    mods = [m for m, on in reg if m.NAME == source or (source is None and on)]
    if source is None:
        for m, on in reg:
            if not on:
                print(f"HEALTH {m.NAME} OFF")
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
    if health_out is not None:
        health_out.extend(health)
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
    for name, n in unique_counts(cs, [m.NAME for m, _ in reg]).items():
        print(f"UNIQUE {name} {n}")
    return (0 if any(h["status"] == "OK" for h in health if h["source"] in results) else 1), new
