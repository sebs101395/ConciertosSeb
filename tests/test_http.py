import httpx

from conciertos.http import UA, make_client
from conciertos.sources import latiquetera


def test_same_host_gap_and_headers():
    now, sleeps, seen = [0.0], [], []

    def handler(request):
        seen.append((now[0], request.headers["User-Agent"], request.url.host))
        return httpx.Response(200, text="<html></html>")

    def sleep(s):
        sleeps.append(s)
        now[0] += s

    client = make_client(httpx.MockTransport(handler), sleep=sleep, clock=lambda: now[0])
    assert client.timeout.read == 20
    latiquetera.fetch(client)  # two GETs to one host
    client.get("https://other.example/")  # other host: no wait
    assert sleeps == [2.0]
    assert seen[1][0] - seen[0][0] >= 2.0
    assert all(ua == UA for _, ua, _ in seen)
