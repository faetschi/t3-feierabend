import argparse
import json
from datetime import UTC, datetime

from . import config, transit
from . import runtime as rt


def main():
    parser = argparse.ArgumentParser(
        prog="t3-feierabend", description="Wiener Linien departures in T3 Code"
    )
    commands = parser.add_subparsers(dest="action", required=True)
    commands.add_parser("search", help="Find platform IDs and directions").add_argument(
        "station"
    )
    for action in ("start", "stop", "status", "check", "run", "uninstall"):
        commands.add_parser(action)
    args = parser.parse_args()
    try:
        if args.action == "search":
            print(
                json.dumps(transit.search(args.station), ensure_ascii=False, indent=2)
            )
            return
        if not rt.SETTINGS.exists():
            parser.error("Run python3 install.py first")
        if args.action == "start":
            rt.start()
        elif args.action == "run":
            rt.worker()
        elif args.action == "stop":
            rt.stop()
        elif args.action == "uninstall":
            rt.stop()
            if (
                rt.OUTPUT.exists()
                and json.loads(rt.OUTPUT.read_text()).get("name") == rt.NAME
            ):
                rt.OUTPUT.unlink()
            rt.PROGRAM.unlink(missing_ok=True)
            print(f"Removed the worker and generated theme. Kept settings in {rt.APP}")
        elif args.action == "status":
            print("running" if rt.running() else "stopped", rt.SETTINGS)
        elif args.action == "check":
            settings = config.load(rt.SETTINGS)
            rows = transit.departures(
                transit.fetch(settings), settings, datetime.now(UTC)
            )
            rt.theme(settings, rows)
            for route, row in zip(settings.routes, rows, strict=True):
                print(
                    route.line,
                    route.label,
                    "→",
                    route.direction,
                    row or "No matching departures",
                )
    except (*rt.ERRORS, RuntimeError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
