import html
import re
from pathlib import Path

from conciertos.sources import ticketmaster

FIX = Path(__file__).parent / "fixtures"

# Oracle: the prototype regex, docs/retired/Conciertos/tracker.ps1:185
PATTERN = re.compile(
    r"""<div role="listitem" class="grid_element">\s*<a href=['"](?P<url>[^'"]+)['"][^>]*>.*?"""
    r"""<h3 class="item_title">(?P<title>[^<]+)</h3>\s*<strong>(?P<date>[^<]+)</strong>\s*<span>(?P<city>[^<]+)</span>""",
    re.S,
)
TARGET = re.compile(r"Bogot|Cota|Chía|Medell|Envigado|Poblado")

# Literal count read from the fixture (regex oracle and parser agree); 78 cards in total
EXPECTED = 48


def test_parse_matches_regex():
    page = (FIX / "ticketmaster_conciertos.html").read_text(encoding="utf-8")
    ms = list(PATTERN.finditer(page))
    kept = [m for m in ms if TARGET.search(html.unescape(m["city"]))]
    events = ticketmaster.parse(page, "Medellín")
    print(len(ms), len(kept), len(events))
    assert len(ms) > len(kept)  # fixture has non-target cities, which are dropped
    assert [e.title for e in events] == [html.unescape(m["title"].strip()) for m in kept]
    assert len(events) == EXPECTED
    for e in events:
        assert e.city in {"Bogotá", "Medellín"}
        assert e.title and e.date_raw and e.venue.startswith("Ver en boletería (")
        assert e.url.startswith("https://www.ticketmaster.co/") and "../" not in e.url
        assert e.source == "ticketmaster"


def test_queue_page_is_empty():
    assert ticketmaster.parse("<html><body>Estás en la cola</body></html>", "Medellín") == []


def _detail(name):
    return (FIX / name).read_text(encoding="utf-8")


def test_parse_detail_medellin():
    d = ticketmaster.parse_detail(_detail("ticketmaster_detail_medellin.html"))
    assert d["venue"] == "City Hall El Rodeo, Medellín" and d["venue_status"] == "ok"
    assert (d["date"], d["time"], d["date_status"]) == ("2027-04-11", "19:00", "ok")
    assert d["price_min"] == 249000 and d["currency"] == "COP"
    assert d["image"].endswith("caifanesinternalbannermedellin.jpg")


def test_parse_detail_multidate_bogota():
    d = ticketmaster.parse_detail(_detail("ticketmaster_detail_bogota.html"))
    assert d["venue"] == "Estadio Nemesio Camacho El Campín, Bogotá" and d["venue_status"] == "ok"
    assert d["date"] is None and d["date_status"] == "not_on_page"
    assert "04, 05 y 06 de Diciembre de 2026" in d["date_raw"] and d["price_min"] is None


def test_block_page_is_blocked():
    d = ticketmaster.parse_detail("<html><body>actividad sospechosa</body></html>")
    assert d["date_status"] == d["venue_status"] == "blocked"


def _ev():
    return ticketmaster.Event(id="a", source="ticketmaster", city="Medellín", title="T", venue="v",
                              date_raw="Consultar fecha", url="https://www.ticketmaster.co/event/x",
                              first_seen="", last_seen="")


def test_enrich_blocked_403_and_block_page_keep_cache():
    import httpx
    from dataclasses import replace

    ev, now = _ev(), "2026-11-27T10:00:00-05:00"
    for resp in (httpx.Response(403, text="no"), httpx.Response(200, text="<html>actividad sospechosa</html>")):
        client = httpx.Client(transport=httpx.MockTransport(lambda r, resp=resp: resp))
        out = ticketmaster.enrich([ev], {}, client, now, lambda s: None)
        assert out[0].date_status == out[0].venue_status == "blocked" and out[0].detail_fetched is None
        good = replace(ev, date="2027-04-11", date_status="ok", venue_status="ok", venue="Good",
                       detail_fetched="2026-11-01T10:00:00-05:00")
        out = ticketmaster.enrich([ev], {ev.id: good}, client, now, lambda s: None)
        assert out[0].date == "2027-04-11" and out[0].venue == "Good"


def test_enrich_cache_skip_and_refetch():
    import httpx
    from dataclasses import replace

    page, hits, sleeps = _detail("ticketmaster_detail_medellin.html"), [], []

    def handler(req):
        hits.append(1)
        return httpx.Response(200, text=page)

    client = httpx.Client(transport=httpx.MockTransport(handler))
    ev, now = _ev(), "2026-11-27T10:00:00-05:00"
    fresh = replace(ev, date="2027-01-01", date_status="ok", detail_fetched="2026-11-26T10:00:00-05:00")
    out = ticketmaster.enrich([ev], {ev.id: fresh}, client, now, sleeps.append)
    assert hits == [] and out[0].date == "2027-01-01"
    old = replace(fresh, detail_fetched="2026-11-19T10:00:00-05:00")
    out = ticketmaster.enrich([ev, replace(ev, id="b")], {ev.id: old}, client, now, sleeps.append)
    assert len(hits) == 2 and out[0].date == "2027-04-11" and out[0].detail_fetched == now
    assert sleeps == [2]


def test_parse_detail_status_sold_out_and_on_sale():
    # real saved pages: Bogota has one sale button titled "Agotado"; Medellin has two dated sale buttons
    assert ticketmaster.parse_detail(_detail("ticketmaster_detail_soldout_bogota.html"))["status"] == "sold_out"
    assert ticketmaster.parse_detail(_detail("ticketmaster_detail_onsale_medellin.html"))["status"] == "active"
    assert ticketmaster.parse_detail(_detail("ticketmaster_detail_medellin.html"))["status"] == "active"


def test_parse_detail_jsonld_availability_sold_out():
    page = _detail("ticketmaster_detail_medellin.html").replace(
        '"priceCurrency":"COP"', '"availability":"https://schema.org/SoldOut","priceCurrency":"COP"')
    assert ticketmaster.parse_detail(page)["status"] == "sold_out"


def test_blocked_page_leaves_status_unchanged():
    import httpx
    from dataclasses import replace

    assert ticketmaster.parse_detail("<html>actividad sospechosa</html>")["status"] == "active"
    ev, now = _ev(), "2026-11-27T10:00:00-05:00"
    good = replace(ev, status="sold_out", date_status="ok", venue_status="ok", venue="Good",
                   detail_fetched="2026-11-01T10:00:00-05:00")
    client = httpx.Client(transport=httpx.MockTransport(lambda r: httpx.Response(200, text="<html>actividad sospechosa</html>")))
    out = ticketmaster.enrich([ev], {ev.id: good}, client, now, lambda s: None)
    assert out[0].status == "sold_out"
    fresh = replace(good, detail_fetched="2026-11-26T10:00:00-05:00")
    assert ticketmaster.enrich([ev], {ev.id: fresh}, client, now, lambda s: None)[0].status == "sold_out"
