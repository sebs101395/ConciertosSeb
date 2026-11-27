"""Command line: `python -m conciertos run|probe`."""
import argparse

import httpx


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="conciertos", description="Rastreador de conciertos")
    sub = parser.add_subparsers(dest="command", required=True)
    run = sub.add_parser("run", help="scrape sources, update data/events.json, notify")
    run.add_argument("--no-telegram", action="store_true", help="do not send Telegram messages")
    run.add_argument("--source", metavar="NAME", help="run only this source")
    sub.add_parser("probe", help="check that each source answers")
    return parser


def make_client(hook) -> httpx.Client:
    return httpx.Client(follow_redirects=True, event_hooks={"response": [hook]})


def _probe_one(mod) -> str:
    last = {}

    def hook(response):
        last["status"] = response.status_code
        last["host"] = response.url.host

    ok, count, error = False, 0, ""
    try:
        with make_client(hook) as client:
            pages = mod.fetch(client)
            count = sum(len(mod.parse(html, city)) for city, html in pages.items())
        ok = count > 0
    except Exception as exc:
        error = " ".join(f"{type(exc).__name__}: {exc}".split())[:120]
    line = (
        f"PROBE {mod.NAME} {'OK' if ok else 'FAIL'} status={last.get('status', '-')} "
        f"host={last.get('host', '-')} count={count}"
    )
    return line + (f" error={error}" if error else "")


def probe() -> int:
    from conciertos.sources import latiquetera, ticketmaster, tuboleta

    for mod in (tuboleta, ticketmaster, latiquetera):
        print(_probe_one(mod))
    return 0


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.command == "probe":
        return probe()
    from conciertos.run import run

    code, _new = run(source=args.source)  # --no-telegram: no notifier until T7
    return code
