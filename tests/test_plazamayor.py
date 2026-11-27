import json
from pathlib import Path

import httpx

from conciertos import run
from conciertos.http import make_client
from conciertos.sources import plazamayor as pm

TEXT = (Path(__file__).parent / "fixtures" / "plazamayor_events_medellin.json").read_text(encoding="utf-8")


def _ev(title, url, cats=(), cost="", start="2026-12-20 20:00:00"):
    return {"title": title, "url": url, "start_date": start, "cost": cost, "venue": [],
            "categories": [{"name": n, "slug": n.lower()} for n in cats]}


def _client(pages):
    def handler(req):
        return httpx.Response(200, json=pages[int(req.url.params.get("page", 1)) - 1] if "page" in req.url.params else pages[0])
    return make_client(transport=httpx.MockTransport(handler), sleep=lambda s: None)


def test_fixture_counts_and_rule():
    n = len(json.loads(TEXT)["events"])
    assert pm.count_items(TEXT) == n
    kept = pm.parse(TEXT, "Medellín")
    assert len(kept) == sum(pm.is_music(e) for e in json.loads(TEXT)["events"])


def test_synthetic_music_event_kept():
    text = json.dumps({"events": [
        _ev("Concierto &amp; Gala", "https://plazamayor.com.co/evento/gala/", cost="$150.000"),
        _ev("Feria", "https://plazamayor.com.co/evento/feria/", cats=["Música"]),
        _ev("Expo", "https://plazamayor.com.co/evento/expo/", cats=["Ferias"]),
    ]})
    evs = pm.parse(text, "Medellín")
    assert [e.title for e in evs] == ["Concierto & Gala", "Feria"]
    e = evs[0]
    assert e.venue == "Plaza Mayor" and e.date == "2026-12-20" and e.time == "20:00" and e.price_min == 150000


def test_fetch_follows_next_rest_url():
    p1 = {"events": [_ev("A", "https://x/a")], "next_rest_url": "https://plazamayor.com.co/wp-json/tribe/events/v1/events/?page=2"}
    p2 = {"events": [_ev("B", "https://x/b")]}
    out = pm.fetch(_client([p1, p2]))
    assert [e["title"] for e in json.loads(out["Medellín"])["events"]] == ["A", "B"]


class _Mod:
    NAME = "plazamayor"
    CITY = "Medellín"

    def __init__(self, events):
        self.events = events

    def fetch(self, client):
        return {"Medellín": json.dumps({"events": self.events})}

    parse = staticmethod(pm.parse)
    count_items = staticmethod(pm.count_items)


def test_scrape_items_but_none_kept_is_ok():
    found, h = run.scrape(_Mod([_ev("Feria", "https://x/f")]), None)
    assert found == [] and h["status"] == "OK" and h["count"] == 0 and h["error"] == "items 1 kept 0"


def test_scrape_zero_events_fails():
    found, h = run.scrape(_Mod([]), None)
    assert found is None and h["status"] == "FAIL" and h["error"] == "0 results"
