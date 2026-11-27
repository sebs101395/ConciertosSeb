"""One polite HTTP client for every source: honest UA, 20 s timeout, >= 2 s between requests to one host."""
import time

import httpx

UA = "conciertos-tracker/0.1"
TIMEOUT_S = 20
MIN_GAP_S = 2.0


def polite_hook(sleep=time.sleep, clock=time.monotonic, gap: float = MIN_GAP_S):
    """Request hook: waits until `gap` seconds have passed since the last request to the same host."""
    last: dict[str, float] = {}

    def hook(request: httpx.Request) -> None:
        host = request.url.host
        if host in last:
            wait = gap - (clock() - last[host])
            if wait > 0:
                sleep(wait)
        last[host] = clock()

    return hook


def make_client(transport=None, sleep=time.sleep, clock=time.monotonic, response_hooks=()) -> httpx.Client:
    """The client every fetch uses (listing and detail pages)."""
    return httpx.Client(
        transport=transport,
        headers={"User-Agent": UA},
        timeout=TIMEOUT_S,
        follow_redirects=True,
        event_hooks={"request": [polite_hook(sleep, clock)], "response": list(response_hooks)},
    )
