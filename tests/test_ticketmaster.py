import html
import re
from pathlib import Path

from conciertos.sources import ticketmaster

FIX = Path(__file__).parent / "fixtures"

# Oracle: the prototype regex, Conciertos/tracker.ps1:185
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
