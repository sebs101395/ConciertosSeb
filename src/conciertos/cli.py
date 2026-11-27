"""Command line: `python -m conciertos run|probe`."""
import argparse

import httpx

from conciertos import http


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="conciertos", description="Rastreador de conciertos")
    sub = parser.add_subparsers(dest="command", required=True)
    run = sub.add_parser("run", help="scrape sources, update data/events.json, notify")
    run.add_argument("--no-telegram", action="store_true", help="do not send Telegram messages")
    run.add_argument("--source", metavar="NAME", help="run only this source")
    sub.add_parser("probe", help="check that each source answers")
    sub.add_parser("test-telegram", help="send one test message to the configured chat")
    return parser


def make_client(hook) -> httpx.Client:
    return http.make_client(response_hooks=[hook])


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
    from conciertos.run import RegistryError, registry

    try:
        reg = registry()
    except RegistryError as exc:
        print(exc)
        return 2
    for mod, on in reg:
        print(_probe_one(mod) if on else f"PROBE {mod.NAME} OFF")
    return 0


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.command == "probe":
        return probe()
    from conciertos import telegram

    if args.command == "test-telegram":
        return telegram.test_message()
    from conciertos.run import run

    code, new = run(source=args.source)
    if not args.no_telegram:
        telegram.notify(new)  # nothing new on a first run (store.merge)
    return code
