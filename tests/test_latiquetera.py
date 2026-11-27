from dataclasses import replace
from pathlib import Path

import httpx

from conciertos import store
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
    page = _detail("latiquetera_detail_medellin_event.html")
    hits = []

    def handler(req):
        hits.append(str(req.url))
        return httpx.Response(200, text=page)

    client = httpx.Client(transport=httpx.MockTransport(handler))
    sleeps = []
    ev = latiquetera.parse((FIX / "latiquetera_medellin.html").read_text(encoding="utf-8"), "Medellín")[0]
    now = "2026-11-27T10:00:00-05:00"
    fresh = replace(ev, date="2026-12-01", date_status="ok", detail_fetched="2026-11-26T10:00:00-05:00")
    assert latiquetera.enrich([ev], {ev.id: fresh}, client, now, sleeps.append)[0].date == "2026-12-01"
    assert hits == []
    old = replace(fresh, detail_fetched="2026-11-19T10:00:00-05:00")
    out = latiquetera.enrich([ev], {ev.id: old}, client, now, sleeps.append)[0]
    assert len(hits) == 1 and out.date == "2026-12-18" and out.city == "Medellín"


def test_chia_card_on_bogota_page_is_dropped():
    assert latiquetera.parse((FIX / "latiquetera_bogota.html").read_text(encoding="utf-8"), "Bogotá") == []
    assert latiquetera.town_city("Chía, CDN") == "" and latiquetera.town_city("Bogotá, D.C., BDC") == "Bogotá"
    assert latiquetera.town_city(None) is None


def test_untagged_card_dropped_by_detail_address_and_link_marked_removed():
    html = (FIX / "latiquetera_bogota.html").read_text(encoding="utf-8")
    html = html.replace('<div class="item-box-tags"><span>Chía, CDN</span></div>', "")
    html = html.replace("Sociedad Sinónima en Chía", "Sociedad Sinónima")  # neither tag nor title names the town
    ev = latiquetera.parse(html, "Bogotá")[0]
    assert ev.city == "Bogotá"  # no tag: the page city, until the detail page says otherwise
    assert latiquetera.parse_detail(_detail("latiquetera_detail_bogota.html"))["town"] == "Chía"
    client = httpx.Client(transport=httpx.MockTransport(
        lambda req: httpx.Response(200, text=_detail("latiquetera_detail_bogota.html"))))
    now = "2026-11-27T10:00:00-05:00"
    assert latiquetera.enrich([ev], {}, client, now, lambda s: None) == []
    old = replace(ev, first_seen="2026-11-20T10:00:00-05:00", last_seen="2026-11-20T10:00:00-05:00")
    events, _ = store.merge([old], {latiquetera.NAME: []}, now)
    assert [e.status for e in events if e.id == ev.id] == ["removed"]


def test_medellin_detail_town_kept():
    assert latiquetera.parse_detail(_detail("latiquetera_detail_medellin_event.html"))["town"] == "Medellín"


def test_title_naming_chia_dropped_without_tag():
    html = (FIX / "latiquetera_bogota.html").read_text(encoding="utf-8")
    html = html.replace('<div class="item-box-tags"><span>Chía, CDN</span></div>', "")
    assert latiquetera.parse(html, "Bogotá") == []
    assert latiquetera.title_other_town("Sociedad Sinónima en Chía")
    assert not latiquetera.title_other_town("Concierto en Vivo Medellín")
