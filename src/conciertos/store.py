"""data/events.json: load, merge one run's results, save atomically.

Safe history (R0-001 item 8): a FAIL source keeps its previous events and adds none;
an event missing from an OK run stays with `last_seen` unchanged; nothing is new on a
first run (no data file). `first_seen` is seeded from the prototype's history.json by URL.
"""
import json
import os
from dataclasses import asdict, fields, replace
from datetime import datetime, timedelta, timezone
from pathlib import Path

from conciertos.model import Concert, Event, Link, make_id, norm_city, norm_title, venue_words

BOGOTA = timezone(timedelta(hours=-5), "America/Bogota")  # no DST in Colombia
VERSION = 2


def now_iso() -> str:
    return datetime.now(BOGOTA).isoformat(timespec="seconds")


def load(path: Path) -> dict | None:
    """The data file as a dict, or None when it does not exist (first run)."""
    if not path.exists():
        return None
    data = json.loads(path.read_text(encoding="utf-8"))
    names = {f.name for f in fields(Event)}
    events = []
    for e in data["events"]:
        kw = {k: v for k, v in e.items() if k in names}
        if "links" in kw:
            kw["links"] = tuple(kw["links"])
        events.append(Event(**kw))
    if data.get("version", 1) < 2:  # v1: ids were title-based; rebuild, keep earliest first_seen
        merged: dict[str, Event] = {}
        for e in events:
            nid = make_id(e.source, e.url, e.title, e.city)
            old = merged.get(nid)
            if old is not None and old.first_seen <= e.first_seen:
                continue
            merged[nid] = replace(e, id=nid)
        events = list(merged.values())
    data["events"] = events
    return data


def load_legacy_first_seen(path: Path) -> dict[str, str]:
    """{url: first_seen ISO with offset} from the prototype's history.json; {} if absent."""
    if not path.exists():
        return {}
    out = {}
    for rec in json.loads(path.read_text(encoding="utf-8-sig")):
        url, seen = rec.get("Url"), rec.get("FirstSeen")
        if url and seen:
            try:
                out[url] = datetime.fromisoformat(seen).replace(tzinfo=BOGOTA).isoformat(timespec="seconds")
            except ValueError:
                continue
    return out


def merge(
    previous: list[Event] | None,
    results: dict[str, list[Event] | None],
    now: str,
    legacy: dict[str, str] | None = None,
) -> tuple[list[Event], list[Event]]:
    """Merge one run. `results[source]` is None for a FAIL source. Returns (events, new)."""
    first_run = previous is None
    by_id = {e.id: e for e in (previous or [])}
    legacy = legacy or {}
    new = []
    for source, found in results.items():
        if found is None:
            continue
        for e in found:
            old = by_id.get(e.id)
            if old is not None:
                by_id[e.id] = replace(e, first_seen=old.first_seen, last_seen=now)
                continue
            ev = replace(e, first_seen=legacy.get(e.url, now), last_seen=now)
            by_id[e.id] = ev
            if not first_run:
                new.append(ev)
        # a link missing from an OK run is marked removed, never deleted (a FAIL source was skipped above)
        seen = {e.id for e in found}
        for eid, old in list(by_id.items()):
            if old.source == source and eid not in seen and old.status != "removed":
                by_id[eid] = replace(old, status="removed")
    events = sorted(by_id.values(), key=lambda e: (e.source, e.city, e.id))
    # "new" means a new concert: every link of it is new this run; one Event stands for it,
    # the first link with a known venue (else the first link)
    new_ids = {e.id for e in new}
    firsts = []
    for c in concerts(events):
        if all(link.event_id in new_ids for link in c.links):
            evs = [by_id[link.event_id] for link in c.links]
            firsts.append(next((e for e in evs if venue_words(e.venue, e.city)), evs[0]))
    return events, sorted(firsts, key=lambda e: (e.source, e.city, e.id))


def concert_status(members: list[Event], date: str | None, today: str) -> str:
    """removed: every link removed; past: date before today; sold_out: every live link sold out (La Tiquetera's
    "Agotado" and Ticketmaster's sold-out marker, T8, set a link sold_out)."""
    live = [m for m in members if m.status != "removed"]
    if not live:
        return "removed"
    if date and date < today:
        return "past"
    return "sold_out" if all(m.status == "sold_out" for m in live) else "active"


def concerts(events: list[Event], today: str | None = None) -> list[Concert]:
    """Group link records into concerts. Same concert: equal norm_title, norm_city and date (date known);
    inside such a group a link joins the first concert whose known venues share a word with its own,
    or any concert when either venue is unknown (venue_words empty). Undated links stay alone."""
    today = today or now_iso()[:10]
    order = sorted(events, key=lambda e: (e.first_seen, e.source, e.id))
    groups: dict[tuple, list[tuple[set, list[Event]]]] = {}
    for e in order:
        key = (norm_title(e.title, e.city), norm_city(e.city), e.date) if e.date else ("", "", e.id)
        words = venue_words(e.venue, e.city)
        clusters = groups.setdefault(key, [])
        for known, members in clusters:
            if not words or not known or words & known:
                members.append(e)
                known |= words
                break
        else:
            clusters.append((set(words), [e]))
    out = []
    for clusters in groups.values():
        for _, members in clusters:
            head = next((m for m in members if venue_words(m.venue, m.city)), members[0])
            out.append(Concert(
                id=members[0].id, title=members[0].title, city=members[0].city, date=members[0].date,
                time=head.time or next((m.time for m in members if m.time), None), venue=head.venue,
                first_seen=min(m.first_seen for m in members), last_seen=max(m.last_seen for m in members),
                links=tuple(Link(m.source, m.url, m.price_min, m.currency, m.id) for m in members),
                status=concert_status(members, members[0].date, today)))
    return sorted(out, key=lambda c: (c.city, c.date or "", c.title, c.id))


def save(path: Path, events: list[Event], health: list[dict], now: str) -> None:
    """Write atomically: temp file beside the target, then os.replace. `concerts` is derived from `events`."""
    path.parent.mkdir(parents=True, exist_ok=True)
    data = {"version": VERSION, "updated": now, "events": [asdict(e) for e in events],
            "concerts": [asdict(c) for c in concerts(events)], "health": health}
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.replace(tmp, path)
