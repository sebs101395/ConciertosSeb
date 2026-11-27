import json

import httpx
import pytest

from conciertos import cli, telegram
from conciertos.model import Event

TOKEN = "123456:SECRET-token-xyz"


def ev(i, title="Banda"):
    return Event(f"id{i}", "tuboleta", "Medellín", title, "Teatro", "1 dic", f"https://x.co/{i}?a=1&b=2",
                 "2026-11-27T10:00:00-05:00", "2026-11-27T10:00:00-05:00")


@pytest.fixture
def creds(monkeypatch, tmp_path):
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", TOKEN)
    monkeypatch.setenv("TELEGRAM_CHAT_ID", "42")
    return tmp_path / "none.json"


def recorder(fail=None):
    calls = []

    def handler(request):
        calls.append(json.loads(request.content))
        if fail:
            raise fail(request)
        return httpx.Response(200, json={"ok": True})

    return calls, httpx.Client(transport=httpx.MockTransport(handler))


def test_one_message_per_batch_escaped(creds, capsys):
    calls, client = recorder()
    sent = telegram.notify([ev(1, "Rock <&> Roll"), ev(2)], client=client, config=creds, sleep=lambda s: None, concerts=[])
    assert sent == 1 and len(calls) == 1
    text = calls[0]["text"]
    assert "Rock &lt;&amp;&gt; Roll" in text and "<&>" not in text
    assert calls[0]["parse_mode"] == "HTML" and calls[0]["chat_id"] == "42"
    assert TOKEN not in capsys.readouterr().out


def test_gap_between_sends(creds):
    calls, client = recorder()
    gaps = []
    many = [ev(i, "T" * 300) for i in range(40)]
    telegram.notify(many, client=client, config=creds, sleep=gaps.append, concerts=[])
    assert len(calls) > 1 and len(gaps) == len(calls) - 1 and all(g >= 1 for g in gaps)
    assert all(len(c["text"]) <= 4096 for c in calls)


def test_no_send_without_new_events(creds):
    calls, client = recorder()
    assert telegram.notify([], client=client, config=creds) == 0 and not calls


def test_token_redacted_on_error(creds, capsys):
    def boom(request):
        return httpx.ConnectError(f"failed for {request.url}")

    calls, client = recorder(fail=boom)
    assert telegram.notify([ev(1)], client=client, config=creds, sleep=lambda s: None, concerts=[]) == 0
    out = capsys.readouterr().out
    assert "TELEGRAM FAIL" in out and "<token>" in out and TOKEN not in out


def test_placeholder_is_missing(monkeypatch, tmp_path):
    monkeypatch.delenv("TELEGRAM_BOT_TOKEN", raising=False)
    monkeypatch.delenv("TELEGRAM_CHAT_ID", raising=False)
    cfg = tmp_path / "config.json"
    cfg.write_text(json.dumps({"telegram": {"enabled": True, "bot_token": "PEGA_AQUI_TU_TOKEN", "chat_id": "1"}}))
    assert telegram.load_credentials(cfg) is None


def _cli(monkeypatch, argv, new):
    sent = []
    monkeypatch.setattr("conciertos.run.run", lambda source=None: (0, new))
    monkeypatch.setattr(telegram, "notify", lambda n: sent.append(n))
    assert cli.main(argv) == 0
    return sent


def test_cli_no_telegram(monkeypatch):
    assert _cli(monkeypatch, ["run", "--no-telegram"], [ev(1)]) == []


def test_cli_first_run_sends_nothing(creds, monkeypatch):
    from conciertos import store

    _events, new = store.merge(None, {"tuboleta": [ev(1)]}, "2026-11-27T10:00:00-05:00", None)
    assert new == []
    calls, client = recorder()
    assert telegram.notify(new, client=client, config=creds) == 0 and not calls


def test_cli_has_test_telegram():
    assert cli.build_parser().parse_args(["test-telegram"]).command == "test-telegram"


def test_alert_lists_every_link_with_price_and_date_reason(creds):
    from dataclasses import replace

    from conciertos import store

    a = replace(ev(1), date="2026-12-01", time="20:00", price_min=120000, currency="COP", date_status="ok")
    b = replace(ev(2), source="latiquetera", url="https://y.co/2", date="2026-12-01", date_status="ok")
    undated = replace(ev(3, "Otra"), date_raw="Consultar fecha", date_status="blocked")
    calls, client = recorder()
    telegram.notify([a, undated], client=client, config=creds, sleep=lambda s: None,
                    concerts=store.concerts([a, b, undated]))
    text = calls[0]["text"]
    assert "Medellín · Teatro" in text and "2026-12-01 20:00" in text
    assert "tuboleta</a> · desde $120.000 COP" in text and "latiquetera</a> · precio no publicado" in text
    assert "Consultar fecha (página bloqueada)" in text


def test_test_message_sends_sample_alert(creds):
    calls, client = recorder()
    assert telegram.test_message(client=client, config=creds) == 0
    assert "Concierto de ejemplo" in calls[0]["text"] and "desde $120.000 COP" in calls[0]["text"]
