"""Telegram alerts: one HTML message per batch of new events; the token never reaches output.

Credentials: env TELEGRAM_BOT_TOKEN / TELEGRAM_CHAT_ID first, then Conciertos/config.json
(`telegram.enabled`, `telegram.bot_token`, `telegram.chat_id`); a `PEGA_AQUI` placeholder is missing.
httpx error text carries the URL (which holds the token), so every error goes through `redact`.
"""
import html
import json
import os
import time
from pathlib import Path

import httpx

CONFIG = Path("Conciertos/config.json")
API = "https://api.telegram.org/bot{token}/sendMessage"
MAX_CHARS = 4000  # Telegram limit is 4096
MIN_GAP_S = 1.0


def load_credentials(config: Path = CONFIG) -> tuple[str, str] | None:
    """(token, chat_id) or None when missing, disabled or a placeholder."""
    token = os.environ.get("TELEGRAM_BOT_TOKEN", "")
    chat = os.environ.get("TELEGRAM_CHAT_ID", "")
    if not (token and chat) and config.exists():
        try:
            tg = json.load(config.open(encoding="utf-8-sig")).get("telegram", {})
        except (OSError, ValueError):
            tg = {}
        if tg.get("enabled", True) is False:
            return None
        token = token or str(tg.get("bot_token", ""))
        chat = chat or str(tg.get("chat_id", ""))
    if not token or not chat or "PEGA_AQUI" in token or "PEGA_AQUI" in chat:
        return None
    return token, chat


def redact(text: str, token: str) -> str:
    return text.replace(token, "<token>") if token else text


def format_event(e) -> str:
    esc = html.escape
    return (
        f"<b>{esc(e.title)}</b>\n{esc(e.city)} · {esc(e.venue)}\n{esc(e.date_raw)} · {esc(e.source)}\n"
        f'<a href="{esc(e.url, quote=True)}">Ver evento</a>'
    )


def build_messages(events) -> list[str]:
    """Batch the new events into as few messages as fit under MAX_CHARS."""
    header = f"Nuevos conciertos ({len(events)})"
    messages, cur = [], header
    for e in events:
        block = format_event(e)
        if len(cur) + 2 + len(block) > MAX_CHARS:
            messages.append(cur)
            cur = block
        else:
            cur += "\n\n" + block
    messages.append(cur)
    return messages


def send(texts: list[str], token: str, chat: str, client: httpx.Client, sleep=time.sleep) -> int:
    """Send each text, >= MIN_GAP_S apart. Returns the number sent OK; prints only redacted lines."""
    sent = 0
    for i, text in enumerate(texts):
        if i:
            sleep(MIN_GAP_S)
        try:
            r = client.post(
                API.format(token=token),
                json={"chat_id": chat, "text": text, "parse_mode": "HTML", "disable_web_page_preview": False},
                timeout=20,
            )
            ok = r.json().get("ok") is True
            err = "" if ok else f"status={r.status_code} {r.text[:200]}"
        except Exception as exc:  # noqa: BLE001 - any failure is reported, redacted
            ok, err = False, f"{type(exc).__name__}: {exc}"
        if ok:
            sent += 1
        else:
            print(redact(" ".join(f"TELEGRAM FAIL {err}".split()), token))
    print(f"TELEGRAM sent {sent}/{len(texts)}")
    return sent


def notify(new_events, client: httpx.Client | None = None, config: Path = CONFIG, sleep=time.sleep) -> int:
    if not new_events:
        return 0
    creds = load_credentials(config)
    if creds is None:
        print("TELEGRAM skipped: no credentials")
        return 0
    with client or httpx.Client() as c:
        return send(build_messages(new_events), *creds, c, sleep=sleep)


def test_message(client: httpx.Client | None = None, config: Path = CONFIG) -> int:
    creds = load_credentials(config)
    if creds is None:
        print("TELEGRAM skipped: no credentials (set TELEGRAM_BOT_TOKEN/TELEGRAM_CHAT_ID or Conciertos/config.json)")
        return 1
    with client or httpx.Client() as c:
        return 0 if send(["Prueba de conciertos-tracker: Telegram funciona."], *creds, c) == 1 else 1
