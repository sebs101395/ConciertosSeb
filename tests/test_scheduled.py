import json
from datetime import datetime, timedelta, timezone

import httpx
import pytest

from conciertos import monitor, run as run_mod, scheduled

NOW = datetime(2026, 11, 27, 12, 0, tzinfo=timezone(timedelta(hours=-5)))
TOKEN = "123456:SECRET-token-xyz"
OK = {"source": "tuboleta", "status": "OK", "count": 3, "error": ""}
FAIL = {"source": "tuboleta", "status": "FAIL", "count": 0, "error": "boom"}


def clock():
    return NOW


@pytest.fixture
def creds(monkeypatch):
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", TOKEN)
    monkeypatch.setenv("TELEGRAM_CHAT_ID", "42")


@pytest.fixture
def no_creds(monkeypatch, tmp_path):
    monkeypatch.delenv("TELEGRAM_BOT_TOKEN", raising=False)
    monkeypatch.delenv("TELEGRAM_CHAT_ID", raising=False)


def recorder():
    calls = []

    def handler(request):
        calls.append(json.loads(request.content))
        return httpx.Response(200, json={"ok": True})

    return calls, httpx.Client(transport=httpx.MockTransport(handler))


def fake_run(monkeypatch, health, code=0, calls=None):
    def run(health_out=None, **kw):
        if calls is not None:
            calls.append(1)
        health_out.extend(health)
        print("HEALTH fake")
        return code, []

    monkeypatch.setattr(run_mod, "run", run)


def log_text(root):
    return (root / "var/logs/run-2026-11-27.log").read_text(encoding="utf-8")


def set_state(root, **kw):
    st = monitor.fresh()
    st.update(kw)
    monitor.save(st, root / monitor.STATE)


def test_lock_held_exits_0(tmp_path, monkeypatch, creds):
    ran = []
    fake_run(monkeypatch, [OK], calls=ran)
    (tmp_path / "var").mkdir()
    (tmp_path / scheduled.LOCK).write_text((NOW - timedelta(minutes=30)).isoformat(), encoding="utf-8")
    assert scheduled.main(no_telegram=True, now=clock, root=tmp_path) == 0
    assert not ran and "lock held" in log_text(tmp_path)
    assert (tmp_path / scheduled.LOCK).exists()  # not ours: left alone


def test_stale_lock_replaced_and_released(tmp_path, monkeypatch, creds):
    ran = []
    fake_run(monkeypatch, [OK], calls=ran)
    (tmp_path / "var").mkdir()
    (tmp_path / scheduled.LOCK).write_text((NOW - timedelta(hours=2)).isoformat(), encoding="utf-8")
    assert scheduled.main(no_telegram=True, now=clock, root=tmp_path) == 0
    assert ran and not (tmp_path / scheduled.LOCK).exists()
    assert "HEALTH fake" in log_text(tmp_path)


def test_skip_when_finished_under_3h(tmp_path, monkeypatch, creds):
    ran = []
    fake_run(monkeypatch, [OK], calls=ran)
    last = (NOW - timedelta(hours=2)).isoformat(timespec="seconds")
    set_state(tmp_path, last_finished=last)
    assert scheduled.main(no_telegram=True, now=clock, root=tmp_path) == 0
    assert not ran and "skip" in log_text(tmp_path)
    assert json.loads((tmp_path / monitor.STATE).read_text())["last_finished"] == last


def test_crash_alert_redacted_exit_1(tmp_path, monkeypatch, creds):
    def boom(**kw):
        raise RuntimeError(f"bad {TOKEN}")

    monkeypatch.setattr(run_mod, "run", boom)
    calls, client = recorder()
    assert scheduled.main(now=clock, root=tmp_path, client=client) == 1
    assert len(calls) == 1 and calls[0]["text"] == "run crashed: RuntimeError: bad <token>"
    assert "Traceback" in log_text(tmp_path)
    assert not (tmp_path / scheduled.LOCK).exists()


def test_gap_alert_sent(tmp_path, monkeypatch, creds):
    fake_run(monkeypatch, [OK])
    set_state(tmp_path, last_finished=(NOW - timedelta(hours=30)).isoformat(timespec="seconds"))
    calls, client = recorder()
    assert scheduled.main(now=clock, root=tmp_path, client=client) == 0
    assert len(calls) == 1 and calls[0]["text"].startswith("ALERTA conciertos: sin ejecucion completa")
    assert json.loads((tmp_path / monitor.STATE).read_text())["last_finished"].startswith("2026-11-27T12:00")


def test_no_credentials_still_succeeds(tmp_path, monkeypatch, no_creds):
    fake_run(monkeypatch, [FAIL, OK])
    st = monitor.fresh()
    st["sources"]["tuboleta"] = {"fails_in_row": 1, "last_status": "FAIL", "alerted": False}
    monitor.save(st, tmp_path / monitor.STATE)
    monkeypatch.chdir(tmp_path)  # telegram.CONFIG is relative to root: none here
    assert scheduled.main(now=clock, root=tmp_path) == 0
    assert "TELEGRAM skipped" in log_text(tmp_path)


def test_log_rotation(tmp_path, monkeypatch, creds):
    fake_run(monkeypatch, [OK])
    logs = tmp_path / "var/logs"
    logs.mkdir(parents=True)
    old, keep = logs / "run-2026-10-01.log", logs / "run-2026-11-10.log"
    old.write_text("x")
    keep.write_text("x")
    assert scheduled.main(no_telegram=True, now=clock, root=tmp_path) == 0
    assert not old.exists() and keep.exists()


@pytest.fixture
def pub(monkeypatch):
    calls = []
    results = []

    def fake(root):
        calls.append(root)
        return results.pop(0) if results else (True, "nothing to publish")

    monkeypatch.setattr(scheduled.publish_mod, "publish", fake)
    return calls, results


def test_publish_ok_line_logged(tmp_path, monkeypatch, creds, pub):
    fake_run(monkeypatch, [OK])
    assert scheduled.main(now=clock, root=tmp_path, client=recorder()[1]) == 0
    assert pub[0] == [tmp_path]
    assert "PUBLISH ok nothing to publish" in log_text(tmp_path)


def test_publish_fail_warns_once_over_two_runs_then_recovers(tmp_path, monkeypatch, creds, pub):
    calls = recorder()[0]
    pub[1].extend([(False, "boom"), (False, "boom"), (True, "pushed")])
    for _ in range(3):
        fake_run(monkeypatch, [OK])
        set_state(tmp_path, **{k: v for k, v in monitor.load(tmp_path / monitor.STATE).items()
                               if k == "publish_fails"})
        client = httpx.Client(transport=httpx.MockTransport(
            lambda r: calls.append(json.loads(r.content)) or httpx.Response(200, json={"ok": True})))
        assert scheduled.main(now=clock, root=tmp_path, client=client) == 0
    texts = [c["text"] for c in calls]
    assert sum("publicación falló" in t for t in texts) == 1
    assert sum("recuperada" in t for t in texts) == 1
    assert "PUBLISH FAIL boom" in log_text(tmp_path)


def test_skip_and_crash_do_not_publish(tmp_path, monkeypatch, creds, pub):
    set_state(tmp_path, last_finished=(NOW - timedelta(hours=1)).isoformat())
    assert scheduled.main(now=clock, root=tmp_path, client=recorder()[1]) == 0
    def boom(**kw):
        raise RuntimeError("x")
    monkeypatch.setattr(run_mod, "run", boom)
    set_state(tmp_path)
    assert scheduled.main(now=clock, root=tmp_path, client=recorder()[1]) == 1
    assert pub[0] == []


def test_no_publish_flag(tmp_path, monkeypatch, creds, pub):
    fake_run(monkeypatch, [OK])
    assert scheduled.main(no_publish=True, now=clock, root=tmp_path, client=recorder()[1]) == 0
    assert pub[0] == [] and "PUBLISH skip" in log_text(tmp_path)


def test_publish_exception_keeps_exit_code(tmp_path, monkeypatch, creds, pub):
    fake_run(monkeypatch, [OK], code=0)
    monkeypatch.setattr(scheduled.publish_mod, "publish", lambda root: 1 / 0)
    assert scheduled.main(now=clock, root=tmp_path, client=recorder()[1]) == 0
    assert "PUBLISH FAIL ZeroDivisionError" in log_text(tmp_path)
