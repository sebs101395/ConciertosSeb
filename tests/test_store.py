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
    monkeypatch.setattr(runmod, "SOURCES", mods)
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


def test_duplicate_card_counted_once(tmp_path, monkeypatch):
    dup = ev(make_id("a", "https://x/e/1", "T1"), "a", "https://x/e/1")
    code, _, data = do_run(tmp_path, monkeypatch, (fake("a", [dup, dup]),))
    assert len(data["events"]) == 1 and data["health"][0]["count"] == 1
    assert json.loads((tmp_path / "events.json").read_text(encoding="utf-8"))["version"] == 2
