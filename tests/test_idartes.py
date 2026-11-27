from pathlib import Path

import httpx

from conciertos.sources import idartes

LISTING = (Path(__file__).parent / "fixtures" / "idartes_listing_bogota.html").read_text(encoding="utf-8")


def test_parse_listing():
    evs = idartes.parse(LISTING, "Bogotá")
    assert idartes.count_items(LISTING) == 9 and len(evs) == 9
    e = next(x for x in evs if x.url.endswith("/noches-pilona-presenta-cereza-sound"))
    assert e.url.startswith("https://www.idartes.gov.co/es/agenda/concierto/")
    assert e.title == "Noches Pilona presenta a Cereza Sound" and e.city == "Bogotá" and e.source == "idartes"
    assert e.date == "2026-12-05" and e.time == "19:00" and e.date_status == "ok"
    assert e.price_min == 0 and e.currency == "COP" and e.image.startswith("https://")


def test_keep_rule_drops_other_categories():
    html = LISTING.replace('ctg-ev-24 position-absolute bg-white">Música', 'ctg-ev-24 position-absolute bg-white">Danza', 1)
    assert idartes.count_items(html) == 9 and len(idartes.parse(html, "Bogotá")) == 8


def test_fetch_uses_music_facet():
    seen = []

    def handler(req):
        seen.append(req.url)
        return httpx.Response(200, text=LISTING)

    out = idartes.fetch(httpx.Client(transport=httpx.MockTransport(handler)))
    assert list(out) == ["Bogotá"] and out["Bogotá"] == LISTING
    assert seen[0].path == "/es/agenda" and seen[0].params["f[0]"] == "ctg:69"
