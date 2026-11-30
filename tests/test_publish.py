import subprocess
from types import SimpleNamespace

from conciertos import monitor, publish

TOKEN = "123456:SECRET-token-xyz-abcdefghij"


def make_runner(branch="main", dirty=True, ahead=1, fail=None, raises=None, stderr=""):
    calls = []

    def runner(cmd, **kw):
        calls.append((cmd, kw))
        sub = cmd[1]
        if raises and sub == raises[0]:
            raise raises[1]
        out = {"rev-parse": branch + "\n", "status": " M data/events.json\n" if dirty else "",
               "rev-list": f"{ahead}\n"}.get(sub, "")
        if fail == sub:
            return SimpleNamespace(returncode=1, stdout="", stderr=stderr)
        return SimpleNamespace(returncode=0, stdout=out, stderr="")

    return runner, calls


def subs(calls):
    return [c[0][1] for c in calls]


def test_commit_and_push(tmp_path, monkeypatch):
    monkeypatch.setattr(publish.shutil, "which", lambda n: "git")
    runner, calls = make_runner()
    assert publish.publish(tmp_path, runner) == (True, "committed and pushed")
    assert subs(calls) == ["rev-parse", "status", "commit", "rev-list", "push"]
    commit = calls[2][0]
    assert commit[-2:] == ["--", "data/events.json"] and commit[3].startswith("data: events ")
    for _, kw in calls:
        assert kw["cwd"] == tmp_path and kw["capture_output"] and kw["text"]
    push_kw = calls[4][1]
    assert push_kw["timeout"] == 120 and push_kw["env"]["GIT_TERMINAL_PROMPT"] == "0"
    assert push_kw["env"]["GCM_INTERACTIVE"] == "never"


def test_no_change_but_ahead_pushes(tmp_path, monkeypatch):
    monkeypatch.setattr(publish.shutil, "which", lambda n: "git")
    runner, calls = make_runner(dirty=False)
    assert publish.publish(tmp_path, runner) == (True, "pushed")
    assert "commit" not in subs(calls)


def test_nothing_to_publish(tmp_path, monkeypatch):
    monkeypatch.setattr(publish.shutil, "which", lambda n: "git")
    runner, calls = make_runner(dirty=False, ahead=0)
    assert publish.publish(tmp_path, runner) == (True, "nothing to publish")
    assert subs(calls) == ["rev-parse", "status", "rev-list"]


def test_push_failure_redacted(tmp_path, monkeypatch):
    monkeypatch.setattr(publish.shutil, "which", lambda n: "git")
    runner, _ = make_runner(fail="push", stderr=f"fatal: https://bob:hunter2@github.com/x failed bot{TOKEN}")
    ok, detail = publish.publish(tmp_path, runner)
    assert not ok and "hunter2" not in detail and TOKEN not in detail and "<auth>@github.com" in detail


def test_git_missing(tmp_path, monkeypatch):
    monkeypatch.setattr(publish.shutil, "which", lambda n: None)
    runner, calls = make_runner()
    assert publish.publish(tmp_path, runner) == (False, "git not found")
    assert not calls


def test_wrong_branch(tmp_path, monkeypatch):
    monkeypatch.setattr(publish.shutil, "which", lambda n: "git")
    runner, calls = make_runner(branch="feature-x")
    ok, detail = publish.publish(tmp_path, runner)
    assert not ok and "feature-x" in detail and subs(calls) == ["rev-parse"]


def test_timeout(tmp_path, monkeypatch):
    monkeypatch.setattr(publish.shutil, "which", lambda n: "git")
    runner, _ = make_runner(raises=("push", subprocess.TimeoutExpired("git", 120)))
    ok, detail = publish.publish(tmp_path, runner)
    assert not ok and "timed out" in detail


def test_record_publish_warns_once_then_recovers():
    st = monitor.fresh()
    assert len(monitor.record_publish(st, False, "boom")) == 1
    assert monitor.record_publish(st, False, "boom") == []
    rec = monitor.record_publish(st, True, "ok")
    assert len(rec) == 1 and "recuperada" in rec[0]
    assert monitor.record_publish(st, True, "ok") == []
    assert "publicación" in monitor.record_publish(st, False, "x")[0]


def test_old_state_loads_with_default(tmp_path):
    p = tmp_path / "m.json"
    st = monitor.fresh()
    del st["publish_fails"]
    monitor.save(st, p)
    assert monitor.load(p)["publish_fails"] == 0
