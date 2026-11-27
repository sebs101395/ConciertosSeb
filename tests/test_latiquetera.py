import re
from pathlib import Path

from conciertos.sources import latiquetera

FIX = Path(__file__).parent / "fixtures"

# Independent oracle: count of card elements in the fixture (class attr, not the CSS rules)
CARD = re.compile(r'<div class="item-box item-box-event ')
EXPECTED = {"medellin": 9, "bogota": 1}
CITY = {"medellin": "Medellín", "bogota": "Bogotá"}


def _events(slug):
    page = (FIX / f"latiquetera_{slug}.html").read_text(encoding="utf-8")
    return page, latiquetera.parse(page, CITY[slug])


def test_counts_match_regex():
    for slug, n in EXPECTED.items():
        page, events = _events(slug)
        assert len(CARD.findall(page)) == n
        assert len(events) == n
        for e in events:
            assert e.source == "latiquetera" and e.city == CITY[slug] and e.venue == "La Tiquetera"
            assert e.title and e.date_raw
            assert e.url.startswith("https://latiquetera.com/")


def test_spot_check_bogota():
    _, events = _events("bogota")
    assert events[0].title == "Sociedad Sinónima en Chía"
    assert events[0].url == "https://latiquetera.com/event/noche-de-baladas-en-chia"


def test_spot_check_medellin():
    page, events = _events("medellin")
    first = re.search(r'<h3 class="item-box-content-title">([^<]+)</h3>', page)[1]
    assert events[0].title == first.strip()
