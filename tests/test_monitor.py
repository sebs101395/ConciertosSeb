from datetime import datetime, timedelta, timezone

from conciertos import monitor

T0 = datetime(2026, 11, 27, 8, 0, tzinfo=timezone(timedelta(hours=-5)))


def h(src, status, err="", count=0):
    return {"source": src, "status": status, "count": count, "error": err}


def test_first_run_and_streaks_no_repeat_then_recovery():
    st = monitor.fresh()
    assert monitor.record(st, [h("tuboleta", "OK", count=5)], T0) == []
    assert st["last_ok"] == st["last_finished"] == T0.isoformat(timespec="seconds")
    assert monitor.record(st, [h("tuboleta", "FAIL", "HTTPError: 403")], T0 + timedelta(hours=12)) == []
    two = monitor.record(st, [h("tuboleta", "FAIL", "HTTPError: 403")], T0 + timedelta(hours=24))
    assert len(two) == 1 and "tuboleta" in two[0] and "FAIL" in two[0] and "403" in two[0] and "2026-11-28" in two[0]
    assert monitor.record(st, [h("tuboleta", "FAIL", "x")], T0 + timedelta(hours=36)) == []
    assert st["sources"]["tuboleta"]["fails_in_row"] == 3
    back = monitor.record(st, [h("tuboleta", "OK", count=4)], T0 + timedelta(hours=48))
    assert len(back) == 1 and "tuboleta" in back[0] and "OK" in back[0]
    assert st["sources"]["tuboleta"] == {"fails_in_row": 0, "last_status": "OK", "alerted": False}


def test_off_and_single_source_untouched():
    st = monitor.fresh()
    monitor.record(st, [h("a", "FAIL"), h("b", "FAIL")], T0)
    monitor.record(st, [h("a", "FAIL"), h("c", "OFF")], T0 + timedelta(hours=1))
    assert st["sources"]["b"]["fails_in_row"] == 1 and "c" not in st["sources"]


def test_error_cut_and_token_removed():
    tok = "123456789:" + "A" * 35
    st = monitor.fresh()
    monitor.record(st, [h("a", "FAIL")], T0)
    [t] = monitor.record(st, [h("a", "FAIL", f"ConnectError: bot{tok}/x " + "z" * 300)], T0)
    assert tok not in t and len(t) < 250


def test_gap_23_vs_25_once():
    st = monitor.fresh()
    assert monitor.gap_message(st, T0) is None
    monitor.record(st, [], T0)
    assert monitor.gap_message(st, T0 + timedelta(hours=23)) is None
    msg = monitor.gap_message(st, T0 + timedelta(hours=25))
    assert msg and "25 h" in msg
    assert monitor.gap_message(st, T0 + timedelta(hours=26)) is None
    monitor.record(st, [], T0 + timedelta(hours=27))
    assert monitor.gap_message(st, T0 + timedelta(hours=52)) is not None


def test_load_missing_corrupt_and_roundtrip(tmp_path, capsys):
    p = tmp_path / "var" / "monitor.json"
    assert monitor.load(p) == monitor.fresh()
    p.parent.mkdir()
    p.write_text("{nope", encoding="utf-8")
    assert monitor.load(p) == monitor.fresh()
    assert capsys.readouterr().out.count("starting fresh") == 2
    st = monitor.fresh()
    monitor.start(st, T0)
    monitor.record(st, [h("a", "FAIL")], T0)
    monitor.save(st, p)
    assert monitor.load(p) == st and not p.with_name("monitor.json.tmp").exists()
