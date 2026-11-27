from dataclasses import replace
from pathlib import Path

import httpx

from conciertos.sources import elcorazon

FIX = Path(__file__).parent / "fixtures"
LISTING = (FIX / "elcorazon_listing_bogota.html").read_text(encoding="utf-8")
DETAIL = (FIX / "elcorazon_detail_bogota.html").read_text(encoding="utf-8")
NOW = "2026-11-27T10:00:00-05:00"


def _maluma():
    return next(e for e in elcorazon.parse(LISTING, "Bogotá") if e.url.endswith("/eventos/maluma/"))


def test_parse_listing():
    evs = elcorazon.parse(LISTING, "Bogotá")
    assert len(evs) == 12  # 14 cards, 2 repeated
    m = _maluma()
    assert m.title == "Maluma" and m.date == "2027-02-05" and m.venue == "Movistar Arena" and m.city == "Bogotá"
    assert m.time is None and m.image and m.source == "elcorazon"


def test_parse_detail():
    d = elcorazon.parse_detail(DETAIL)
    assert d["date"] == "2027-02-05" and d["time"] == "21:00" and d["venue"] == "Corazón de Bogotá"
    assert d["price_min"] == 216500 and d["currency"] == "COP" and d["image"]


def test_enrich_cache_refetch_and_block():
    hits = []

    def handler(req):
        hits.append(str(req.url))
        return httpx.Response(200, text=DETAIL if len(hits) < 3 else "<html>blocked</html>")

    client = httpx.Client(transport=httpx.MockTransport(handler))
    e = _maluma()
    fresh = replace(e, time="20:00", detail_fetched="2026-11-26T10:00:00-05:00")
    assert elcorazon.enrich([e], {e.id: fresh}, client, NOW, lambda s: None)[0].time == "20:00"
    assert hits == []
    out = elcorazon.enrich([e], {}, client, NOW, lambda s: None)[0]
    assert len(hits) == 1 and out.time == "21:00" and out.detail_fetched == NOW and out.venue == "Corazón de Bogotá"
    old = replace(out, detail_fetched="2026-11-19T10:00:00-05:00")
    assert elcorazon.enrich([e], {e.id: old}, client, NOW, lambda s: None)[0].time == "21:00" and len(hits) == 2
    kept = elcorazon.enrich([e], {e.id: old}, client, NOW, lambda s: None)[0]  # third GET: no JSON-LD
    assert kept.time == "21:00" and kept.detail_fetched == old.detail_fetched


def test_enrich_http_error_marks_blocked():
    client = httpx.Client(transport=httpx.MockTransport(lambda r: httpx.Response(403)))
    e = replace(_maluma(), date=None, date_status="parse_failed")
    assert elcorazon.enrich([e], {}, client, NOW, lambda s: None)[0].date_status == "blocked"
