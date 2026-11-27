import dataclasses

import pytest

from conciertos.cli import main
from conciertos.model import Event


def test_smoke(capsys):
    with pytest.raises(SystemExit) as exc:
        main(["run", "--help"])
    assert exc.value.code == 0
    out = capsys.readouterr().out
    assert "--no-telegram" in out and "--source" in out
    assert [f.name for f in dataclasses.fields(Event)][-2:] == ["first_seen", "last_seen"]
