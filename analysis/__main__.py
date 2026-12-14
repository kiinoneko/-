"""Run from the repository root with python -m analysis."""

import argparse
import json
from pathlib import Path

from jsonschema.exceptions import SchemaError

from .catalog import Catalog, STATES, read_json
from .fares import compare
from .routes import trace


def main():
    cli = argparse.ArgumentParser(description="JR交通情報基盤")
    commands = cli.add_subparsers(dest="command", required=True)
    commands.add_parser("validate", help="台帳全体を検証")
    add = commands.add_parser("register", help="新規1件を検証。保存には --write が必要")
    add.add_argument("file", type=Path)
    add.add_argument("--write", action="store_true")
    query = commands.add_parser("query", help="指定日に適用される確認済み情報を抽出")
    query.add_argument("--operator", required=True)
    query.add_argument("--on", required=True)
    query.add_argument("--subject")
    query.add_argument("--kind", choices=["rule", "route", "station", "transfer", "timetable", "fare"])
    query.add_argument("--calendar", choices=["weekday", "weekend_holiday"])
    fares = commands.add_parser("compare", help="大人片道の登録額で通しと各駅分割を比較")
    fares.add_argument("--operator", required=True)
    fares.add_argument("--on", required=True)
    fares.add_argument("--from", dest="origin", required=True)
    fares.add_argument("--to", dest="destination", required=True)
    fares.add_argument("--split", action="append", default=[], help="分割候補1駅。複数回指定可")
    fares.add_argument("--ticket", choices=["paper", "ic"], default="paper")
    path = commands.add_parser("trace", help="指定した路線順で確認済みの駅配列と接続駅を照会")
    path.add_argument("--operator", required=True)
    path.add_argument("--on", required=True)
    path.add_argument("--from", dest="origin", required=True)
    path.add_argument("--to", dest="destination", required=True)
    path.add_argument("--via", action="append", required=True, help="路線ID。乗車順に指定")
    path.add_argument("--junction", action="append", help="各路線間の接続駅。乗車順に全接続を指定")
    args = cli.parse_args()
    try:
        catalog = Catalog()
        if args.command == "validate":
            counts = {state: sum(len(rows) for (_, s), rows in catalog.batches.items()
                                 if state == s) for state in STATES}
            result = {"status": "ok", "sources": len(catalog.sources), **counts}
        elif args.command == "register":
            result = catalog.register(read_json(args.file), args.write)
        elif args.command == "trace":
            result = trace(catalog, args.operator, args.on, args.origin, args.destination, args.via, args.junction)
        elif args.command == "compare":
            result = compare(catalog, args.operator, args.on, args.origin, args.destination,
                             args.split, args.ticket)
        else:
            result = catalog.query(args.operator, args.on, args.subject,
                                   kind=args.kind, calendar=args.calendar)
    except (ValueError, OSError, SchemaError) as exc:
        cli.exit(1, f"ERROR: {exc}\n")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
