"""Publish data/events.json after a scheduled run: commit it when changed, push main when ahead of origin.

Never prompts (GIT_TERMINAL_PROMPT=0, GCM_INTERACTIVE=never), never raises: returns (ok, detail)."""
import os
import shutil
import subprocess
from datetime import datetime
from pathlib import Path

from conciertos import monitor

DATA = "data/events.json"
BRANCH = "main"
TIMEOUT = 120
TAIL = 300


def _tail(proc) -> str:
    text = ((proc.stderr or "") + (proc.stdout or "")).strip()
    return monitor.redact(text[-TAIL:]) or f"exit {proc.returncode}"


def publish(root: Path, runner=subprocess.run) -> tuple[bool, str]:
    if shutil.which("git") is None:
        return False, "git not found"
    env = {**os.environ, "GIT_TERMINAL_PROMPT": "0", "GCM_INTERACTIVE": "never"}

    def git(*args):
        return runner(["git", *args], cwd=root, capture_output=True, text=True, timeout=TIMEOUT, env=env)

    try:
        proc = git("rev-parse", "--abbrev-ref", "HEAD")
        if proc.returncode != 0:
            return False, _tail(proc)
        branch = proc.stdout.strip()
        if branch != BRANCH:
            return False, f"on branch {branch}, not {BRANCH}"
        done = []
        proc = git("status", "--porcelain", "--", DATA)
        if proc.returncode != 0:
            return False, _tail(proc)
        if proc.stdout.strip():
            stamp = datetime.now().astimezone().isoformat(timespec="seconds")
            proc = git("commit", "-m", f"data: events {stamp}", "--", DATA)
            if proc.returncode != 0:
                return False, _tail(proc)
            done.append("committed")
        proc = git("rev-list", "--count", f"origin/{BRANCH}..{BRANCH}")
        if proc.returncode != 0:
            return False, _tail(proc)
        if int(proc.stdout.strip() or 0) > 0:
            proc = git("push", "origin", BRANCH)
            if proc.returncode != 0:
                return False, _tail(proc)
            done.append("pushed")
        return True, " and ".join(done) or "nothing to publish"
    except subprocess.TimeoutExpired:
        return False, f"git timed out after {TIMEOUT}s"
    except (OSError, ValueError) as e:
        return False, monitor.redact(f"{type(e).__name__}: {e}")[:TAIL]
