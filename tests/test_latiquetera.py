from dataclasses import replace
from pathlib import Path

import httpx

from conciertos.sources import latiquetera

FIX = Path(__file__).parent / "fixtures"


def _detail(name):
    return (FIX / name).read_text(encoding="utf-8")


def test_parse_detail_medellin_event_sold_out():
    d = latiquetera.parse_detail(_detail("latiquetera_detail_medellin_event.html"))
    assert d["date"] == "2026-12-18" and d["time"] == "20:00" and d["date_status"] == "ok"
    assert d["venue"] == "PATIO TEATRO CLAUSTRO" and d["price_min"] == 75800 and d["currency"] == "COP"
    assert d["image"].startswith("https://latiquetera.com/img/") and d["status"] == "sold_out"


def test_parse_detail_bogota_finalizado_not_sold_out():
    d = latiquetera.parse_detail(_detail("latiquetera_detail_bogota.html"))
    assert d["date"] == "2027-03-06" and d["time"] == "20:00"
    assert d["venue"] == "Centro de Eventos Autopista Norte" and d["price_min"] == 115000  # 92000 is a Finalizado presale tier
    assert d["status"] == "active"


def test_organizer_page_follows_first_event():
    org = _detail("latiquetera_detail_medellin.html")
    page = _detail("latiquetera_detail_medellin_event.html")
    assert latiquetera.parse_detail(org)["date_status"] == "parse_failed"
    hits = []

    def handler(req):
        hits.append(str(req.url))
        return httpx.Response(200, text=org if "/events/view/" not in str(req.url) else page)

    client = httpx.Client(transport=httpx.MockTransport(handler))
    ev = latiquetera.parse((FIX / "latiquetera_medellin.html").read_text(encoding="utf-8"), "Medellín")[0]
    out = latiquetera.enrich([ev], {}, client, "2026-11-27T10:00:00-05:00", lambda s: None)[0]
    assert len(hits) == 2 and hits[1].startswith("https://latiquetera.com/site/patio-de-baile/events/view/")
    assert out.date == "2026-12-18" and out.time == "20:00" and out.venue == "PATIO TEATRO CLAUSTRO"
    assert out.price_min == 75800 and out.status == "sold_out" and out.city == "Medellín"


def test_enrich_cache_and_refetch():
    page = _detail("latiquetera_detail_bogota.html")
    hits = []

    def handler(req):
        hits.append(str(req.url))
        return httpx.Response(200, text=page)

    client = httpx.Client(transport=httpx.MockTransport(handler))
    sleeps = []
    ev = latiquetera.parse((FIX / "latiquetera_bogota.html").read_text(encoding="utf-8"), "Bogotá")[0]
    now = "2026-11-27T10:00:00-05:00"
    fresh = replace(ev, date="2026-12-01", date_status="ok", detail_fetched="2026-11-26T10:00:00-05:00")
    assert latiquetera.enrich([ev], {ev.id: fresh}, client, now, sleeps.append)[0].date == "2026-12-01"
    assert hits == []
    old = replace(fresh, detail_fetched="2026-11-19T10:00:00-05:00")
    out = latiquetera.enrich([ev], {ev.id: old}, client, now, sleeps.append)[0]
    assert len(hits) == 1 and out.date == "2027-03-06" and out.city == "Bogotá"
