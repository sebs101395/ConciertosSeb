import html
import re
from pathlib import Path

import pytest

from conciertos.sources import tuboleta

FIX = Path(__file__).parent / "fixtures"

# Oracle: the prototype regex, Conciertos/tracker.ps1:138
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
