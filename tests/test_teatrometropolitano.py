from pathlib import Path

from conciertos.sources import teatrometropolitano as tm

HTML = (Path(__file__).parent / "fixtures" / "teatrometropolitano_listing_medellin.html").read_text(encoding="utf-8")


def test_listing_parse_keeps_music_only():
    evs = tm.parse(HTML, "Medellín")
    titles = [e.title for e in evs]
    assert tm.count_items(HTML) == 8 and len(evs) == 6
    assert "El Mesías" in titles and "Ballet Cascanueces" not in titles and "Plim Plim Energía Musical" not in titles
    e = next(e for e in evs if e.title == "El Mesías")
    assert e.city == "Medellín" and e.date == "2026-12-10" and e.time == "19:00" and e.date_status == "ok"
    assert e.url == "https://teatrometropolitano.com/programacion/eventos/el-mesias/383" and e.source == tm.NAME
    assert next(e for e in evs if e.title == "Santiago Cruz").date == "2026-12-11"
