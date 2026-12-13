"""Validation, registration and read-only queries over the versioned JSON files."""

import json
import math
import re
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from tempfile import NamedTemporaryFile
from urllib.parse import urlsplit

from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parents[1]
JST = timezone(timedelta(hours=9))
STATES = ("provisional", "verified")


def unique_object(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError(f"JSON キー重複: {key}")
        obj[key] = value
    return obj


def finite_number(text):
    value = float(text)
    if not math.isfinite(value):
        raise ValueError(f"有限でない数値: {text}")
    return value


def read_json(path):
    try:
        return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique_object,
                          parse_float=finite_number, parse_constant=finite_number)
    except ValueError as exc:
        raise ValueError(f"{path}: {exc}") from exc


def read_list(path):
    rows = read_json(path)
    if not isinstance(rows, list):
        raise ValueError(f"{path}: JSON 配列が必要です")
    return rows


def validator(path):
    schema = read_json(path)
    Draft202012Validator.check_schema(schema)
    return Draft202012Validator(schema, format_checker=Draft202012Validator.FORMAT_CHECKER)


def check_row(checker, row, label):
    error = next(checker.iter_errors(row), None)
    if error:
        raise ValueError(f"{label} {error.json_path}: {error.message}")


def citations(row):
    yield row["source_id"]
    for ref in row.get("references", []):
        yield ref["source_id"]


def check_periods(records):
    # A common rule shares its key with every company. Distinct companies may
    # publish different local values if no common rule covers the same dates.
    groups = defaultdict(list)
    for row in records:
        conditions = row["conditions"].copy()
        # Midnight rollover changes the event time, not its identity.
        if row["kind"] == "timetable":
            conditions.pop("day_offset")
        key = (row["kind"], row["subject_id"], row["attribute"],
               tuple(sorted(conditions.items())))
        start = row["valid_from"] or "0001-01-01"
        end = row["valid_to"] or "9999-12-31"
        if end < start:
            raise ValueError(f'{row["record_id"]}: 適用期間が逆転しています')
        entry = (start, end, row["operator_id"], row["record_id"])
        groups[key].append(entry)
        # Station numbers and positions are unique within a route, across stations.
        if row["kind"] == "station" and row["attribute"] in ("sequence", "station_number"):
            slot = ("route_slot", row["conditions"]["route_id"], row["attribute"], row["value"])
            groups[slot].append(entry)
        if row["kind"] == "route" and row["attribute"] == "section_id":
            groups["section_id", row["value"]].append(entry)
        # A departure slot cannot acquire two destinations or train classes
        # for the same calendar just by adding a different condition.
        if row["kind"] == "timetable" and conditions.get("scope") == "local_rapid":
            if conditions.get("role") in ("first", "last"):
                slot = tuple(conditions.get(k) for k in
                             ("route_id", "direction", "calendar", "role"))
                groups["local_rapid", row["subject_id"], row["attribute"], slot].append(entry)

    for intervals in groups.values():
        last = {}
        for start, end, owner, rid in sorted(intervals):
            for other, (until, prev_id) in last.items():
                if (owner == other or "common" in (owner, other)) and start <= until:
                    raise ValueError(f"{prev_id} / {rid}: 同一条件の適用期間が重複しています")
            last[owner] = (end, rid)


class Catalog:
    def __init__(self, root=ROOT):
        self.root = Path(root)
        self.today = datetime.now(JST).date().isoformat()
        self.sources = {}
        self.records = {}
        self.batches = {}
        self.owners = {"common": self.root / "common"}
        for path in sorted((self.root / "companies").iterdir()):
            if path.is_dir():
                if path.name == "common" or not re.fullmatch(r"[a-z][a-z0-9-]*", path.name):
                    raise ValueError(f"不正な事業者ID: {path.name}")
                self.owners[path.name] = path
        if "jr-central" not in self.owners:
            raise ValueError("companies/jr-central が必要です")

        self.load_sources()
        self.record_schema = validator(self.root / "schema/record.schema.json")
        for owner, folder in self.owners.items():
            for status in STATES:
                path = folder / (status + ".json")
                batch = read_list(path)
                self.batches[owner, status] = batch
                for pos, row in enumerate(batch):
                    self.check_record(row, f"{path}[{pos}]")
                    if (row["operator_id"], row["status"]) != (owner, status):
                        raise ValueError(f'{path}: {row["record_id"]} の部門または状態が不一致です')
                    self.records[row["record_id"]] = row
        check_periods(self.records.values())

    def load_sources(self):
        checker = validator(self.root / "schema/source.schema.json")
        seen = set()
        for pos, src in enumerate(read_list(self.root / "sources/registry.json")):
            check_row(checker, src, f"sources/registry.json[{pos}]")
            sid = src["source_id"]
            parts = urlsplit(src["url"])
            if not parts.hostname or parts.username is not None or parts.password is not None:
                raise ValueError(f"{sid}: 認証情報を含まない公開URLが必要です")
            identity = (src["url"], src["edition"])
            if sid in self.sources or identity in seen:
                raise ValueError(f"{sid}: 出典IDまたはURLと版が重複しています")
            if src["operator_id"] not in self.owners or src["checked_at"] > self.today:
                raise ValueError(f"{sid}: 未登録の部門または未来の確認日です")
            self.sources[sid] = src
            seen.add(identity)

    def check_record(self, row, label):
        check_row(self.record_schema, row, label)
        rid = row["record_id"]
        if rid in self.records:
            raise ValueError(f"{rid}: レコードID重複")
        owner = row["operator_id"]
        if owner not in self.owners or (owner == "common" and row["kind"] != "rule"):
            raise ValueError(f"{rid}: 部門または共通制度の種別が不正です")
        if row["kind"] == "fare":
            cond = row["conditions"]
            if row["subject_id"] != cond["from"] or cond["from"] == cond["to"]:
                raise ValueError(f"{rid}: 発駅・着駅と対象IDが不整合です")
        if row["kind"] == "station" and row["attribute"] == "connecting_route":
            target = row["conditions"].get("to")
            if target is not None and row["value"] != target:
                raise ValueError(f"{rid}: 接続相手の路線IDが不一致です")
        basis = row.get("period_basis")
        if basis == "observation" and (not row["valid_from"] or row["valid_from"] != row["valid_to"]):
            raise ValueError(f"{rid}: 観測は対象の1日だけに限定してください")
        if basis == "unknown" and (row["valid_from"] or row["valid_to"] or row["status"] != "provisional"):
            raise ValueError(f"{rid}: 期間不明は日付未指定の未検証情報に限ります")
        if basis in ("edition", "effective") and not row["valid_from"]:
            raise ValueError(f"{rid}: 版または施行の基準日が必要です")
        if not row["checked_at"] <= row["updated_at"] <= self.today:
            raise ValueError(f"{rid}: 事実確認日・更新日の順序が不正です")
        for sid in citations(row):
            src = self.sources.get(sid)
            if not src or src["operator_id"] != owner:
                raise ValueError(f"{rid}: 出典 {sid} が未登録または担当部門が不一致です")
            if row["checked_at"] > src["checked_at"]:
                raise ValueError(f"{rid}: 出典 {sid} を再確認してください")
            if row["status"] == "verified" and (
                    src["type"] != "official" or src["role"] != "evidence"):
                raise ValueError(f"{rid}: 確認済みには公式の根拠資料が必要です ({sid})")

    def register(self, row, write=False):
        """Validate a single addition. Only replace its destination after all checks."""
        self.check_record(row, "candidate")
        check_periods([*self.records.values(), row])
        key = row["operator_id"], row["status"]
        path = self.owners[key[0]] / (key[1] + ".json")
        if write:
            batch = self.batches[key]
            content = json.dumps([*batch, row], ensure_ascii=False, indent=2, allow_nan=False)
            with NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
                tmp_path = Path(tmp.name)
            try:
                tmp_path.write_text(content + "\n", encoding="utf-8")
                tmp_path.chmod(path.stat().st_mode & 0o777)
                if read_list(path) != batch:
                    raise ValueError(f"{path}: 読込後に変更されました。再検査してください")
                tmp_path.replace(path)
            finally:
                tmp_path.unlink(missing_ok=True)
            batch.append(row)
            self.records[row["record_id"]] = row
        return {"written": write, "record_id": row["record_id"],
                "path": path.relative_to(self.root).as_posix()}

    def query(self, operator_id, on, subject_id=None, *, kind=None, calendar=None):
        if operator_id == "common" or operator_id not in self.owners:
            raise ValueError(f"未登録の事業者: {operator_id}")
        if date.fromisoformat(on).isoformat() != on:
            raise ValueError("対象日は YYYY-MM-DD で指定してください")
        if calendar and kind != "timetable":
            raise ValueError("--calendar は --kind timetable と併用してください")
        rows = [
            row for row in self.records.values()
            if row["status"] == "verified" and row["operator_id"] in ("common", operator_id)
            and row["valid_from"] <= on <= (row["valid_to"] or "9999-12-31")
            and (subject_id is None or row["subject_id"] == subject_id)
            and (kind is None or row["kind"] == kind)
            and (calendar is None or row["conditions"].get("calendar") == calendar)
        ]
        ids = sorted({sid for row in rows for sid in citations(row)})
        return {
            "schema_version": 1, "operator_id": operator_id, "on": on,
            **({"kind": kind} if kind else {}),
            **({"calendar": calendar} if calendar else {}),
            "subject_id": subject_id, "status": "matched" if rows else "no_data",
            "records": sorted(rows, key=lambda r: r["record_id"]),
            "sources": [self.sources[sid] for sid in ids],
        }
