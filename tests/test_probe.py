import httpx

from conciertos import cli
from conciertos.sources import elcorazon, idartes, latiquetera, plazamayor, teatrometropolitano, ticketmaster, tuboleta


def test_probe_ok_and_fail(monkeypatch, capsys):
    def handler(request):
        if request.url.host == "www.tuboleta.com":
            return httpx.Response(200, text="<html></html>")
        return httpx.Response(503, text="no")

    def make_client(hook):
        return httpx.Client(
            transport=httpx.MockTransport(handler),
            follow_redirects=True,
            event_hooks={"response": [hook]},
        )

    monkeypatch.setattr(cli, "make_client", make_client)
    monkeypatch.setattr(tuboleta, "parse", lambda html, city: [1])
    monkeypatch.setattr(ticketmaster, "parse", lambda html, city: [1])
    monkeypatch.setattr(latiquetera, "parse", lambda html, city: [1])
    monkeypatch.setattr(teatrometropolitano, "parse", lambda html, city: [1])
    monkeypatch.setattr(plazamayor, "parse", lambda html, city: [1])
    monkeypatch.setattr(elcorazon, "parse", lambda html, city: [1])
    monkeypatch.setattr(idartes, "parse", lambda html, city: [1])

    assert cli.main(["probe"]) == 0
    lines = capsys.readouterr().out.splitlines()
    assert len(lines) == 7
    assert lines[0] == "PROBE tuboleta OK status=200 host=www.tuboleta.com count=2"
    for line in lines[1:]:
        assert " FAIL status=503 " in line and "count=0 error=HTTPStatusError" in line
