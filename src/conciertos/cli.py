"""Command line: `python -m conciertos run|probe`."""
import argparse


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="conciertos", description="Rastreador de conciertos")
    sub = parser.add_subparsers(dest="command", required=True)
    run = sub.add_parser("run", help="scrape sources, update data/events.json, notify")
    run.add_argument("--no-telegram", action="store_true", help="do not send Telegram messages")
    run.add_argument("--source", metavar="NAME", help="run only this source")
    sub.add_parser("probe", help="check that each source answers")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    print(f"{args.command}: not implemented yet")
    return 0
