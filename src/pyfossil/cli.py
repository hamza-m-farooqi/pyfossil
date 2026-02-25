import argparse
import json
import sys

from .api import connect


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="pyfossil")
    parser.add_argument("path", help="Path to database file")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("stats", help="Show database stats")
    sub.add_parser("verify", help="Verify record checksums")

    compact_p = sub.add_parser("compact", help="Compact database file")
    compact_p.add_argument("--output", help="Output path for compacted db")

    args = parser.parse_args(argv)

    db = connect(args.path)
    try:
        if args.command == "stats":
            stats = db.stats()
            print(json.dumps(stats, indent=2, sort_keys=True))
            return 0
        if args.command == "verify":
            result = db.verify()
            print(json.dumps(result, indent=2, sort_keys=True))
            if result.get("bad") or result.get("truncated"):
                return 2
            return 0
        if args.command == "compact":
            out = db.compact(args.output)
            print(out)
            return 0
    finally:
        db.close()
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
