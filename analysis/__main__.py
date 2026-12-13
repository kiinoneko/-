"""Run from the repository root with python -m analysis."""

import argparse
import json
from pathlib import Path

from jsonschema.exceptions import SchemaError

from .catalog import Catalog, STATES, read_json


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
    args = cli.parse_args()
    try:
        catalog = Catalog()
        if args.command == "validate":
            counts = {state: sum(len(rows) for (_, s), rows in catalog.batches.items()
                                 if state == s) for state in STATES}
            result = {"status": "ok", "sources": len(catalog.sources), **counts}
        elif args.command == "register":
            result = catalog.register(read_json(args.file), args.write)
        else:
            result = catalog.query(args.operator, args.on, args.subject)
    except (ValueError, OSError, SchemaError) as exc:
        cli.exit(1, f"ERROR: {exc}\n")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
