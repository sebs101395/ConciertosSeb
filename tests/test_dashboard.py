"""Dashboard page test: serves index.html + fixture over 127.0.0.1, dumps the DOM with headless Edge."""
import functools
import http.server
import shutil
import subprocess
import threading
from pathlib import Path
from urllib.parse import quote

import pytest
from selectolax.lexbor import LexborHTMLParser

ROOT = Path(__file__).resolve().parent.parent
FIXTURE = ROOT / "tests" / "fixtures" / "dashboard_events.json"
EDGE = Path("C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe")
HOSTILE = "<img src=x onerror=alert(1)>"
PNG = bytes.fromhex(
    "89504e470d0a1a0a0000000d49484452000000010000000108060000001f15c489"
    "0000000d49444154789c6360000002000001e221bc330000000049454e44ae426082")

# expected visible ids, in order: date, undated last, then time
DATED = ["c-b", "c-a", "c-c", "c-d"]
UNDATED = ["c-e"]
ALL = DATED + UNDATED
QUERIES = {
    "": ALL,  # ids() lists #concerts then #undated
    "city=" + quote("Bogotá"): ["c-b", "c-d"],
    "source=ticketmaster": ["c-a", "c-d"],
    "venue=" + quote("Teatro Y"): ["c-d"],
    "month=2099-03": ["c-a", "c-c"],
    "month=sin-fecha": ["c-e"],
}


class _Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


@pytest.fixture(scope="module")
def dumps(tmp_path_factory):
    if not EDGE.exists():
        pytest.skip(f"Edge not found at {EDGE}")
    site = tmp_path_factory.mktemp("site")
    shutil.copy(ROOT / "index.html", site / "index.html")
    shutil.copytree(ROOT / "assets", site / "assets")
    (site / ".nojekyll").write_bytes(b"")
    (site / "img.png").write_bytes(PNG)
    server = http.server.ThreadingHTTPServer(
        ("127.0.0.1", 0), functools.partial(_Quiet, directory=str(site)))
    port = server.server_address[1]
    (site / "data").mkdir()
    (site / "data" / "events.json").write_text(
        FIXTURE.read_text(encoding="utf-8").replace("PORT", str(port)), encoding="utf-8")
    threading.Thread(target=server.serve_forever, daemon=True).start()
    out = {}
    try:
        for i, q in enumerate(QUERIES):
            url = f"http://127.0.0.1:{port}/index.html" + ("?" + q if q else "")
            cmd = [str(EDGE), "--headless=new", "--dump-dom", "--virtual-time-budget=5000",
                   "--timeout=15000", f"--user-data-dir={site / ('profile%d' % i)}",
                   "--no-first-run", url]
            proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
            try:
                stdout, _ = proc.communicate(timeout=40)
            finally:
                proc.kill()
            out[q] = LexborHTMLParser(stdout.decode("utf-8", "replace"))
        yield out
    finally:
        server.shutdown()
        server.server_close()


def ids(tree):
    return [a.attributes["data-id"] for a in tree.css("#concerts article.concert, #undated article.concert")]


def test_ready_and_clean(dumps):
    body = dumps[""].css_first("body")
    assert body.attributes["data-state"] == "ready"
    assert body.attributes["data-errors"] == "0"


def test_order_and_hidden(dumps):
    t = dumps[""]
    assert ids(t) == ALL  # past and removed absent
    assert [a.attributes["data-id"] for a in t.css("#concerts article.concert")] == DATED
    sec = t.css_first("section#undated")
    assert sec.css_first("h2").text() == "Sin fecha confirmada" and "hidden" not in sec.attributes
    assert [a.attributes["data-id"] for a in sec.css("article.concert")] == UNDATED
    secs = [n.attributes.get("id") for n in t.css("main > section")]
    assert secs == ["concerts", "undated"]  # the undated section follows #concerts
    link = t.css_first("a#undated-link")
    assert link.attributes["href"] == "#undated" and "hidden" not in link.attributes
    assert link.text() == "1 sin fecha confirmada"
    assert t.css_first("#count").text() == "4 conciertos"


def test_undated_hidden_when_none(dumps):
    t = dumps["city=" + quote("Bogotá")]
    assert "hidden" in t.css_first("section#undated").attributes
    assert "hidden" in t.css_first("a#undated-link").attributes


def test_badges(dumps):
    t = dumps[""]
    card = lambda i: t.css_first(f'article[data-id="{i}"]')
    assert [n.parent.parent.parent.attributes["data-id"] for n in t.css(".badge-new")] == ["c-a"]
    assert [n.parent.parent.parent.attributes["data-id"] for n in t.css(".badge-soldout")] == ["c-b"]
    assert card("c-b").css_first(".concert-price").text() == "Gratis"
    assert [a.text() for a in card("c-a").css("a.concert-link")] == ["TuBoleta", "Ticketmaster"]
    assert card("c-e").css_first(".concert-date").text() == "Sin fecha confirmada"


def test_hostile_title_is_text(dumps):
    t = dumps[""]
    titles = [n.text() for n in t.css(".concert-title")]
    assert HOSTILE in titles
    assert len(t.css("img")) == len(t.css("img.concert-img")) == 2  # c-a and c-c only


def test_filter_options(dumps):
    t = dumps[""]
    vals = lambda s: [o.attributes["value"] for o in t.css(f"#{s} option")]
    assert vals("f-city") == ["", "Bogotá", "Medellín"]
    assert vals("f-source") == ["", "latiquetera", "ticketmaster", "tuboleta"]
    assert vals("f-venue") == ["", "Movistar Arena", "Teatro X", "Teatro Y"]
    assert vals("f-month") == ["", "2099-01", "2099-03", "2099-04", "sin-fecha"]


@pytest.mark.parametrize("query", [q for q in QUERIES if q])
def test_query_filters(dumps, query):
    assert ids(dumps[query]) == QUERIES[query]


def test_no_innerhtml():
    assert "innerHTML" not in (ROOT / "assets" / "dashboard.js").read_text(encoding="utf-8")
