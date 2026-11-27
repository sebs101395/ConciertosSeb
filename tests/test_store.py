import json
from types import SimpleNamespace

from conciertos import run as runmod
from conciertos import store
from conciertos.model import Event, make_id


def ev(i, source="tuboleta", url=None):
    return Event(id=i, source=source, city="Medellín", title=f"T{i}", venue="V", date_raw="Consultar fecha",
                 url=url or f"https://x/{i}", first_seen="", last_seen="")


def fake(name, behaviour):
    def fetch(client):
        if isinstance(behaviour, Exception):
            raise behaviour
        return {"Medellín": ""}

    return SimpleNamespace(NAME=name, fetch=fetch, parse=lambda html, city: list(behaviour))


def do_run(tmp_path, monkeypatch, mods, legacy=None):
    monkeypatch.setattr(runmod, "registry", lambda config=None: [(m, True) for m in mods])
    code, new = runmod.run(data=tmp_path / "events.json", legacy=legacy or tmp_path / "none.json", client=object())
    return code, new, store.load(tmp_path / "events.json")


def test_first_run_marks_nothing_new(tmp_path, monkeypatch):
    code, new, data = do_run(tmp_path, monkeypatch, (fake("a", [ev("1", "a")]),))
    assert code == 0 and new == [] and len(data["events"]) == 1


def test_fail_source_keeps_events_and_marks_none_new(tmp_path, monkeypatch):
    do_run(tmp_path, monkeypatch, (fake("a", [ev("1", "a")]), fake("b", [ev("2", "b")])))
    for bad in (RuntimeError("blocked"), []):
        code, new, data = do_run(tmp_path, monkeypatch, (fake("a", [ev("1", "a")]), fake("b", bad)))
        assert code == 0 and new == []
        assert {e.id for e in data["events"]} == {"1", "2"}
        assert [h["status"] for h in data["health"]] == ["OK", "FAIL"]
    code, _, _ = do_run(tmp_path, monkeypatch, (fake("a", []), fake("b", RuntimeError("x"))))
    assert code == 1


def test_absent_event_keeps_first_seen_and_is_not_new_on_return(tmp_path, monkeypatch):
    do_run(tmp_path, monkeypatch, (fake("a", [ev("1", "a"), ev("2", "a")]),))
    first = {e.id: e.first_seen for e in store.load(tmp_path / "events.json")["events"]}
    _, new, data = do_run(tmp_path, monkeypatch, (fake("a", [ev("1", "a"), ev("3", "a")]),))
    assert [e.id for e in new] == ["3"]
    assert {e.id for e in data["events"]} == {"1", "2", "3"}
    _, new, data = do_run(tmp_path, monkeypatch, (fake("a", [ev("1", "a"), ev("2", "a"), ev("3", "a")]),))
    assert new == []
    assert {e.id: e.first_seen for e in data["events"]}["2"] == first["2"]


def test_first_seen_imported_from_legacy_history(tmp_path, monkeypatch):
    legacy = tmp_path / "history.json"
    rec = [{"Id": "X", "Url": "https://x/1", "FirstSeen": "2026-11-23T09:38:59"}]
    legacy.write_text(json.dumps(rec), encoding="utf-8-sig")
    _, _, data = do_run(tmp_path, monkeypatch, (fake("a", [ev("1", "a"), ev("2", "a")]),), legacy=legacy)
    seen = {e.id: e.first_seen for e in data["events"]}
    assert seen["1"] == "2026-11-23T09:38:59-05:00"
    assert seen["2"] != seen["1"]


def test_make_id_url_path_not_title():
    a = make_id("s", "https://x.co/e/Foo/?utm=1", "A")
    assert a == make_id("s", "https://y.co/e/foo", "B")
    assert a != make_id("s", "https://x.co/e/bar", "A")
    assert make_id("s", "", "T", "C") == make_id("s", "https://x.co", "t", "c")


def test_v1_migration_rebuilds_ids_keeps_earliest_first_seen(tmp_path):
    rec = lambda i, url, seen: {"id": i, "source": "a", "city": "M", "title": "T", "venue": "V",
                                "date_raw": "d", "url": url, "first_seen": seen, "last_seen": seen}
    path = tmp_path / "events.json"
    path.write_text(json.dumps({"events": [
        rec("o1", "https://x/e/1", "2026-11-02T00:00:00-05:00"),
        rec("o2", "https://x/e/1/", "2026-11-01T00:00:00-05:00"),
        rec("o3", "https://x/e/2", "2026-11-03T00:00:00-05:00")], "health": []}), encoding="utf-8")
    evs = store.load(path)["events"]
    assert len(evs) == 2 and {e.id for e in evs} == {make_id("a", "https://x/e/1", "T"), make_id("a", "https://x/e/2", "T")}
    assert {e.url: e.first_seen for e in evs}["https://x/e/1/"] == "2026-11-01T00:00:00-05:00"
    assert evs[0].date_status == "not_fetched"


def link(source, slug, title, date, venue, price=None, city="Medellín"):
    url = f"https://{source}.co/e/{slug}"
    return Event(id=make_id(source, url, title), source=source, city=city, title=title, venue=venue,
                 date_raw="d", url=url, first_seen="", last_seen="", date=date, price_min=price, currency="COP")


TB = link("tuboleta", "karol", "KAROL G – Tropicoqueta Tour 2026", "2026-12-05", "Estadio Atanasio Girardot", 250000)
TM = link("ticketmaster", "karol-g-med", "Karol G Tropicoqueta - Medellín", "2026-12-05",
          "Ver en boletería (5 Dic)", 260000)


def test_same_concert_on_two_sources_is_one_record_with_both_links():
    cs = store.concerts([TB, TM])
    assert len(cs) == 1 and cs[0].venue == "Estadio Atanasio Girardot" and cs[0].date == "2026-12-05"
    assert {(l.source, l.url, l.price_min) for l in cs[0].links} == {
        ("tuboleta", TB.url, 250000), ("ticketmaster", TM.url, 260000)}


def test_tour_dates_and_distinct_venues_stay_apart():
    day2 = link("ticketmaster", "karol-g-med-2", TM.title, "2026-12-06", TM.venue)
    other = link("latiquetera", "karol-x", TB.title, "2026-12-05", "Teatro Metropolitano")
    undated = link("latiquetera", "karol-y", TB.title, None, TB.venue)
    bogota = link("tuboleta", "karol-bog", TB.title, "2026-12-05", TB.venue, city="Bogotá")
    cs = store.concerts([TB, TM, day2, other, undated, bogota])
    assert len(cs) == 5
    assert sorted(len(c.links) for c in cs) == [1, 1, 1, 1, 2]


def test_new_link_to_known_concert_is_not_new_and_run_prints_counts(tmp_path, monkeypatch, capsys):
    do_run(tmp_path, monkeypatch, (fake("tuboleta", [TB]),))
    _, new, data = do_run(tmp_path, monkeypatch, (fake("tuboleta", [TB]), fake("ticketmaster", [TM])))
    assert new == [] and len(data["events"]) == 2
    saved = json.loads((tmp_path / "events.json").read_text(encoding="utf-8"))["concerts"]
    assert len(saved) == 1 and len(saved[0]["links"]) == 2
    assert [l for l in capsys.readouterr().out.splitlines() if l.startswith("COUNTS")][-1] == "COUNTS parsed 2 links 2 stored 1 merged 1 removed 0"
    a = link("tuboleta", "fito", "Fito Páez", "2026-12-10", "Teatro Metropolitano")
    b = link("latiquetera", "fito-p", "FITO PAEZ en Medellín", "2026-12-10", "La Tiquetera")
    _, new, _ = do_run(tmp_path, monkeypatch, (fake("tuboleta", [TB, a]), fake("latiquetera", [b])))
    assert [e.title for e in new] == ["Fito Páez"]


def test_duplicate_card_counted_once(tmp_path, monkeypatch):
    dup = ev(make_id("a", "https://x/e/1", "T1"), "a", "https://x/e/1")
    code, _, data = do_run(tmp_path, monkeypatch, (fake("a", [dup, dup]),))
    assert len(data["events"]) == 1 and data["health"][0]["count"] == 1
    assert json.loads((tmp_path / "events.json").read_text(encoding="utf-8"))["version"] == 2


def test_missing_link_marked_removed_never_deleted_and_fail_source_removes_nothing(tmp_path, monkeypatch, capsys):
    do_run(tmp_path, monkeypatch, (fake("a", [ev("1", "a"), ev("2", "a")]), fake("b", [ev("3", "b")])))
    _, _, data = do_run(tmp_path, monkeypatch, (fake("a", [ev("1", "a")]), fake("b", RuntimeError("down"))))
    status = {e.id: e.status for e in data["events"]}
    assert status == {"1": "active", "2": "removed", "3": "active"}
    assert [l for l in capsys.readouterr().out.splitlines() if l.startswith("COUNTS")][-1].endswith("removed 1")
    _, new, data = do_run(tmp_path, monkeypatch, (fake("a", [ev("1", "a"), ev("2", "a")]), fake("b", [ev("3", "b")])))
    assert new == [] and all(e.status == "active" for e in data["events"])


def test_concert_status_removed_past_sold_out():
    from dataclasses import replace
    gone, soon = replace(TB, status="removed"), replace(TB, id="x", date="2027-01-10", status="sold_out")
    old = replace(TB, id="y", title="Otro show", date="2026-11-01")
    got = {c.id: c.status for c in store.concerts([gone, soon, old], today="2026-11-27")}
    assert got == {TB.id: "removed", "x": "sold_out", "y": "past"}
    # one live link of two keeps the concert alive
    assert [c.status for c in store.concerts([gone, replace(TM, status="active")], today="2026-11-27")] == ["active"]
