import html
import re
from pathlib import Path

import pytest

from conciertos.sources import tuboleta

FIX = Path(__file__).parent / "fixtures"

# Oracle: the prototype regex, docs/retired/Conciertos/tracker.ps1:138
PATTERN = re.compile(
    r'<a class="content-link-container[^"]*" href="(?P<url>[^"]+)".*?'
    r'<div class="fs-8 fs-md-7 text-uppercase fw-bold mb-1">\s*<span>\s*(?P<title>[^<]+?)\s*</span>.*?'
    r'<div class="fs-8 fs-md-7 text-grey">\s*<span>\s*(?P<venue>[^<]+?)\s*</span>',
    re.S,
)

# Literal counts read from the fixtures (regex oracle and parser agree)
EXPECTED = {"Medellín": ("tuboleta_medellin.html", 21), "Bogotá": ("tuboleta_bogota.html", 25)}


@pytest.mark.parametrize("city", list(EXPECTED))
def test_parse_matches_regex(city):
    name, n = EXPECTED[city]
    page = (FIX / name).read_text(encoding="utf-8")
    oracle = [html.unescape(m["title"].strip()) for m in PATTERN.finditer(page)]
    events = tuboleta.parse(page, city)
    print(city, len(events))
    assert [e.title for e in events] == oracle
    assert len(events) == n
    for e in events:
        assert e.title and e.city == city and e.venue and e.url.startswith("https://www.tuboleta.com/")


def test_queue_page_is_empty():
    assert tuboleta.parse("<html><body>Estás en la cola</body></html>", "Medellín") == []


def _detail(name):
    return (FIX / name).read_text(encoding="utf-8")


def test_listing_has_no_date():
    page = (FIX / "tuboleta_medellin.html").read_text(encoding="utf-8")
    for e in tuboleta.parse(page, "Medellín"):
        assert e.date_raw == "Consultar fecha" and e.date is None and e.date_status == "not_fetched"


def test_parse_detail_medellin():
    d = tuboleta.parse_detail(_detail("tuboleta_detail_medellin.html"))
    assert d["date"] == "2026-11-27" and d["time"] == "20:00" and d["date_status"] == "ok"
    assert d["venue"] == "Polideportivo Sur" and d["currency"] == "COP"
    assert d["price_min"] > 0 and d["image"].endswith(".png")


def test_parse_detail_bogota():
    d = tuboleta.parse_detail(_detail("tuboleta_detail_bogota.html"))
    assert d["date"] == "2026-11-27" and d["time"] == "20:00"
    assert d["venue"] == "El Corazón de Bogotá - Arena"
    assert d["price_min"] == 239300
    assert d["image"].endswith("Camila-Adios-Wolrd-Tour.png")


def test_enrich_cache_and_refetch():
    import httpx
    from dataclasses import replace

    page = _detail("tuboleta_detail_bogota.html")
    hits = []

    def handler(req):
        hits.append(str(req.url))
        return httpx.Response(200, text=page if "nodate" not in str(req.url) else "<html></html>")

    client = httpx.Client(transport=httpx.MockTransport(handler))
    sleeps = []
    ev = tuboleta.parse((FIX / "tuboleta_bogota.html").read_text(encoding="utf-8"), "Bogotá")[0]
    now = "2026-11-27T10:00:00-05:00"
    fresh = replace(ev, date="2026-12-01", date_status="ok", detail_fetched="2026-11-26T10:00:00-05:00")
    out = tuboleta.enrich([ev], {ev.id: fresh}, client, now, sleeps.append)
    assert hits == [] and out[0].date == "2026-12-01"
    old = replace(fresh, detail_fetched="2026-11-19T10:00:00-05:00")
    out = tuboleta.enrich([ev], {ev.id: old}, client, now, sleeps.append)
    assert len(hits) == 1 and out[0].date == "2026-11-27" and out[0].detail_fetched == now
    ev2 = replace(ev, id="x", url=ev.url + "-nodate")
    out = tuboleta.enrich([ev, ev2], {}, client, now, sleeps.append)
    assert out[1].date is None and out[1].date_status == "not_on_page"
    assert sleeps == [2]
