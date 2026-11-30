"""Run monitor: per-source FAIL streaks and the gap since the last finished run, kept in var/monitor.json.

Pure functions plus load/save; sending the texts is the caller's job."""
import json
import os
import re
from datetime import datetime, timedelta
from pathlib import Path

STATE = Path("var/monitor.json")
VERSION = 1
FAILS_TO_ALERT = 2
GAP = timedelta(hours=24)
ERR_MAX = 120
_TOKEN = re.compile(r"(bot)?\d{6,}:[A-Za-z0-9_-]{20,}")
_URL_AUTH = re.compile(r"://[^/\s@]+@")


def fresh() -> dict:
    return {"version": VERSION, "last_started": None, "last_finished": None, "last_ok": None,
            "gap_alerted": False, "publish_fails": 0, "sources": {}}


def load(path: Path = STATE) -> dict:
    """State from disk; missing or corrupt -> fresh state with a printed note."""
    try:
        state = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(state, dict) or state.get("version") != VERSION or not isinstance(state.get("sources"), dict):
            raise ValueError("bad shape")
    except FileNotFoundError:
        print(f"MONITOR no state at {path}: starting fresh")
        return fresh()
    except (ValueError, OSError) as e:
        print(f"MONITOR state {path} unreadable ({type(e).__name__}): starting fresh")
        return fresh()
    state.setdefault("gap_alerted", False)
    state.setdefault("publish_fails", 0)
    return state


def save(state: dict, path: Path = STATE) -> None:
    """Atomic like store.save: temp file beside the target, then os.replace."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(state, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.replace(tmp, path)


def redact(text) -> str:
    """Telegram tokens and user:pass@ in URLs removed (cookbook C0001)."""
    return _URL_AUTH.sub("://<auth>@", _TOKEN.sub("<token>", str(text or "")))


def clean_error(error) -> str:
    return _TOKEN.sub("<token>", str(error or ""))[:ERR_MAX]


def start(state: dict, now: datetime) -> None:
    state["last_started"] = now.isoformat(timespec="seconds")


def gap_message(state: dict, now: datetime) -> str | None:
    """Warning when the last finished run is more than 24 h before now; once per gap."""
    last = state.get("last_finished")
    if not last or state.get("gap_alerted"):
        return None
    then = datetime.fromisoformat(last)
    if now - then <= GAP:
        return None
    state["gap_alerted"] = True
    hours = int((now - then).total_seconds() // 3600)
    return f"ALERTA conciertos: sin ejecucion completa desde {last} ({hours} h) - {now.isoformat(timespec='seconds')}"


def record(state: dict, health: list[dict], now: datetime) -> list[str]:
    """Update streaks from this run's health records; return warning texts. OFF/absent sources untouched."""
    stamp = now.isoformat(timespec="seconds")
    texts = []
    for h in health:
        status = h.get("status")
        if status not in ("OK", "FAIL"):
            continue
        name = h["source"]
        s = state["sources"].setdefault(name, {"fails_in_row": 0, "last_status": None, "alerted": False})
        if status == "FAIL":
            s["fails_in_row"] += 1
            if s["fails_in_row"] >= FAILS_TO_ALERT and not s["alerted"]:
                s["alerted"] = True
                texts.append(f"ALERTA {name} FAIL {s['fails_in_row']} veces seguidas: "
                             f"{clean_error(h.get('error'))} - {stamp}")
        else:
            if s["alerted"]:
                texts.append(f"RECUPERADO {name} OK {h.get('count', 0)}: {clean_error(h.get('error'))} - {stamp}")
            s["fails_in_row"], s["alerted"] = 0, False
        s["last_status"] = status
    state["last_finished"] = stamp
    state["gap_alerted"] = False
    if any(h.get("status") == "OK" for h in health):
        state["last_ok"] = stamp
    return texts


def record_publish(state: dict, ok: bool, detail: str, now: datetime | None = None) -> list[str]:
    """Publish fail streak: one warning at the first failure, one recovery note after a streak."""
    stamp = f" - {now.isoformat(timespec='seconds')}" if now else ""
    fails = state.get("publish_fails", 0)
    if not ok:
        state["publish_fails"] = fails + 1
        if fails == 0:
            return [f"ALERTA publicación falló: {redact(detail)[:ERR_MAX * 2]}{stamp}"]
        return []
    state["publish_fails"] = 0
    if fails:
        return [f"publicación recuperada tras {fails} fallos{stamp}"]
    return []
