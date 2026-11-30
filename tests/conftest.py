import subprocess

import pytest


@pytest.fixture(autouse=True)
def _no_real_git(monkeypatch):
    """Any test that reaches a real subprocess git call fails loudly (fake runners are passed explicitly)."""
    def boom(*a, **kw):
        raise RuntimeError(f"real subprocess call in test: {a[:1]}")

    monkeypatch.setattr(subprocess, "run", boom)
    monkeypatch.setattr(subprocess, "Popen", boom)
