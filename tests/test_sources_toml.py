import json

from conciertos import cli
from conciertos import run as runmod
from test_store import ev, fake


def go(tmp_path, monkeypatch, reg, **kw):
    monkeypatch.setattr(runmod, "registry", lambda config=None: reg)
    return runmod.run(data=tmp_path / "events.json", legacy=tmp_path / "none.json", client=object(), **kw)


def ids(tmp_path):
    return sorted((e["id"], e["status"]) for e in json.loads((tmp_path / "events.json").read_text("utf-8"))["events"])


def test_repo_file_matches_modules():
    assert [(m.NAME, on) for m, on in runmod.registry()] == [
        ("tuboleta", True), ("ticketmaster", True), ("latiquetera", True),
        ("teatrometropolitano", True), ("plazamayor", True), ("elcorazon", True), ("idartes", True)]


def test_unknown_and_missing_names_stop_run(tmp_path, capsys):
    cfg = tmp_path / "sources.toml"
    cfg.write_text("tuboleta = true\nnosuch = false\n", encoding="utf-8")
    code, _ = runmod.run(data=tmp_path / "events.json", client=object(), config=cfg)
    out = capsys.readouterr().out
    assert code == 2 and "nosuch" in out and "ticketmaster" in out and "latiquetera" in out
    assert not (tmp_path / "events.json").exists()


def test_off_source_keeps_links_and_source_flag_runs_it(tmp_path, monkeypatch, capsys):
    a, b = fake("a", [ev("1", "a")]), fake("b", [ev("2", "b")])
    go(tmp_path, monkeypatch, [(a, True), (b, True)])
    before = ids(tmp_path)
    b_gone = fake("b", [ev("3", "b")])
    capsys.readouterr()
    code, _ = go(tmp_path, monkeypatch, [(a, True), (b_gone, False)])
    out = capsys.readouterr().out
    assert code == 0 and "HEALTH b OFF" in out.splitlines()
    assert ids(tmp_path) == before
    go(tmp_path, monkeypatch, [(a, True), (b_gone, False)], source="b")
    assert ("2", "removed") in ids(tmp_path) and ("3", "active") in ids(tmp_path)


def test_unique_per_source(tmp_path, monkeypatch, capsys):
    a = fake("a", [ev("1", "a"), ev("2", "a")])
    go(tmp_path, monkeypatch, [(a, True), (fake("b", [ev("3", "b")]), True), (fake("c", []), True)])
    lines = capsys.readouterr().out.splitlines()
    i = next(k for k, l in enumerate(lines) if l.startswith("COUNTS"))
    assert lines[i + 1:] == ["UNIQUE a 2", "UNIQUE b 1", "UNIQUE c 0"]


def test_probe_skips_off_source(monkeypatch, capsys):
    a, b = fake("a", []), fake("b", [])
    monkeypatch.setattr(runmod, "registry", lambda config=None: [(a, False), (b, False)])
    assert cli.main(["probe"]) == 0
    assert capsys.readouterr().out.splitlines() == ["PROBE a OFF", "PROBE b OFF"]
