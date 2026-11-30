"""Unattended run (`python -m conciertos scheduled`): lock, log file, monitor alerts, notify.

Meant for pythonw (no console): stdout/stderr go to var/logs/run-YYYY-MM-DD.log before anything prints."""
import sys
import traceback
from datetime import datetime, timedelta
from pathlib import Path

import httpx

from conciertos import monitor, publish as publish_mod, run as run_mod, store, telegram

LOCK = Path("var/scheduled.lock")
LOGS = Path("var/logs")
LOCK_MAX = timedelta(hours=1)
SKIP_UNDER = timedelta(hours=3)
LOG_KEEP = timedelta(days=30)


def _now() -> datetime:
    return datetime.now().astimezone()


def _lock_age(path: Path, now: datetime) -> timedelta | None:
    """Age of the lock, or None when it is absent or unreadable (treated as stale)."""
    try:
        return now - datetime.fromisoformat(path.read_text(encoding="utf-8").strip())
    except (OSError, ValueError):
        return None


def _rotate(logs: Path, now: datetime) -> None:
    """Delete run-YYYY-MM-DD.log files whose date is more than 30 days before now."""
    for p in logs.glob("run-*.log"):
        try:
            day = datetime.strptime(p.stem[4:], "%Y-%m-%d").date()
        except ValueError:
            continue
        if now.date() - day > LOG_KEEP:
            p.unlink(missing_ok=True)


def _alert(texts: list[str], no_telegram: bool, root: Path, client) -> None:
    if not texts or no_telegram:
        return
    creds = telegram.load_credentials(root / telegram.CONFIG)
    if creds is None:
        print("TELEGRAM skipped: no credentials")
        return
    with client or httpx.Client() as c:
        telegram.send(texts, *creds, c)


def _publish(state, no_publish: bool, no_telegram: bool, now, root: Path, client) -> None:
    """Publish events.json; never raises, never changes the exit code."""
    try:
        if no_publish:
            print("PUBLISH skip --no-publish")
            return
        ok, detail = publish_mod.publish(root)
        print(f"PUBLISH {'ok' if ok else 'FAIL'} {detail}")
        _alert(monitor.record_publish(state, ok, detail, now()), no_telegram, root, client)
    except Exception as exc:  # noqa: BLE001 - publishing must not break the run
        print(f"PUBLISH FAIL {type(exc).__name__}: {monitor.redact(exc)}")


def main(no_telegram: bool = False, no_publish: bool = False, now=_now, root: Path = Path("."), client=None) -> int:
    lock = root / LOCK
    lock.parent.mkdir(parents=True, exist_ok=True)
    age = _lock_age(lock, now()) if lock.exists() else None
    log_path = root / LOGS / f"run-{now().date().isoformat()}.log"
    log_path.parent.mkdir(parents=True, exist_ok=True)
    out, err = sys.stdout, sys.stderr
    log = log_path.open("a", encoding="utf-8", buffering=1)
    sys.stdout = sys.stderr = log  # pythonw gives None streams: redirect before any print
    code = 1
    holds_lock = False
    state = state_path = None
    try:
        stamp = now().isoformat(timespec="seconds")
        if age is not None and age < LOCK_MAX:
            print(f"SCHEDULED {stamp} lock held ({int(age.total_seconds() // 60)} min old): exit")
            return 0
        lock.write_text(now().isoformat(timespec="seconds"), encoding="utf-8")
        holds_lock = True
        print(f"SCHEDULED {stamp} start")
        try:
            _rotate(root / LOGS, now())
            state_path = root / monitor.STATE
            state = monitor.load(state_path)
            monitor.start(state, now())
            gap = monitor.gap_message(state, now())
            if gap:
                _alert([gap], no_telegram, root, client)
            last = state.get("last_finished")
            if last and now() - datetime.fromisoformat(last) < SKIP_UNDER:
                print(f"SCHEDULED skip: last finished {last} is under 3 h old")
                return 0
            health: list[dict] = []
            code, new = run_mod.run(data=root / run_mod.DATA, legacy=root / run_mod.LEGACY,
                                    config=root / run_mod.CONFIG, health_out=health)
            if not no_telegram and new:
                saved = store.load(root / telegram.DATA)
                telegram.notify(new, client=client, config=root / telegram.CONFIG,
                                concerts=store.concerts(saved["events"]) if saved else [])
            if health:
                _alert(monitor.record(state, health, now()), no_telegram, root, client)
            _publish(state, no_publish, no_telegram, now, root, client)
            print(f"SCHEDULED done exit {code}")
        except Exception as exc:  # noqa: BLE001 - logged and alerted, exit 1
            code = 1
            traceback.print_exc()
            creds = telegram.load_credentials(root / telegram.CONFIG)
            text = f"run crashed: {type(exc).__name__}: {exc}"
            _alert([telegram.redact(text, creds[0] if creds else "")], no_telegram, root, client)
        finally:
            if state is not None:
                monitor.save(state, state_path)
        return code
    finally:
        if holds_lock:
            lock.unlink(missing_ok=True)
        sys.stdout, sys.stderr = out, err
        log.close()
