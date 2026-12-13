"""Synthetic evidence stays in temporary directories, never in the live registry."""

import json
import shutil
import tempfile
import unittest
from pathlib import Path

from analysis.catalog import Catalog, ROOT, STATES, read_json


def save(path, obj):
    path.write_text(json.dumps(obj, ensure_ascii=False) + "\n", encoding="utf-8")


def source(sid="TEST-1", owner="jr-central", **changes):
    return {"source_id": sid, "operator_id": owner, "publisher": "テスト用",
            "title": "架空の規則", "url": f"https://example.invalid/{sid}",
            "type": "official", "role": "evidence", "edition": "1",
            "checked_at": "2025-06-01", **changes}


def fact(rid="DEMO-1", **changes):
    return {"record_id": rid, "operator_id": "jr-central", "kind": "rule",
            "subject_id": "jr:DEMO", "attribute": "enabled", "conditions": {},
            "value": True, "status": "verified", "source_id": "TEST-1",
            "locator": "架空の第1条", "valid_from": "2025-01-01", "valid_to": None,
            "checked_at": "2025-05-31", "updated_at": "2025-06-01", **changes}


class CatalogTest(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.root = Path(work.name)
        shutil.copytree(ROOT / "schema", self.root / "schema")
        self.company = self.root / "companies/jr-central"
        self.registry = self.root / "sources/registry.json"
        self.registry.parent.mkdir()
        for folder in (self.company, self.root / "common", self.root / "companies/jr-example"):
            folder.mkdir(parents=True)
            for state in STATES:
                save(folder / f"{state}.json", [])
        save(self.registry, [source(), source("TEST-2", "common"),
                             source("TEST-3", "jr-example"),
                             source("S007", role="index", checked_at="2026-12-13")])

    def test_repository_is_valid(self):
        Catalog()

    def test_register_preview_write_reload_and_exclude_provisional(self):
        path = self.company / "provisional.json"
        row = read_json(ROOT / "tests/examples/route.json")
        catalog = Catalog(self.root)
        self.assertFalse(catalog.register(row)["written"])
        self.assertEqual(read_json(path), [])
        self.assertTrue(catalog.register(row, write=True)["written"])
        self.assertEqual(read_json(path), [row])
        result = Catalog(self.root).query("jr-central", "2026-12-13")
        self.assertEqual((result["status"], result["records"], result["sources"]),
                         ("no_data", [], []))

    def test_inclusive_boundaries_and_revision(self):
        catalog = Catalog(self.root)
        catalog.register(fact(valid_to="2025-02-28"), write=True)
        catalog.register(fact("DEMO-2", valid_from="2025-03-01", value=False), write=True)
        catalog = Catalog(self.root)
        for on, values in [("2024-12-31", []), ("2025-01-01", [True]),
                           ("2025-02-28", [True]), ("2025-03-01", [False])]:
            result = catalog.query("jr-central", on)
            self.assertEqual([r["value"] for r in result["records"]], values)
            self.assertEqual(result["sources"], [source()] if values else [])

    def test_scope_subject_and_evidence_filter(self):
        catalog = Catalog(self.root)
        catalog.register(fact(), write=True)
        shared = fact("DEMO-2", operator_id="common", subject_id="jr:OTHER", source_id="TEST-2")
        catalog.register(shared, write=True)
        other = fact("DEMO-3", operator_id="jr-example", source_id="TEST-3", value=False)
        catalog.register(other, write=True)
        result = catalog.query("jr-central", "2025-01-01")
        self.assertEqual(result["records"], [fact(), shared])
        other_result = catalog.query("jr-example", "2025-01-01", "jr:DEMO")
        self.assertEqual(other_result["records"], [other])
        self.assertEqual([s["source_id"] for s in other_result["sources"]], ["TEST-3"])

    def test_reject_duplicate_and_conflicting_period_without_writing(self):
        catalog = Catalog(self.root)
        row = fact(valid_to="2025-06-01", conditions={"a": "1", "b": "2"})
        catalog.register(row, write=True)
        for bad in [fact(), fact("DEMO-2", conditions={"b": "2", "a": "1"},
                                 valid_from="2025-06-01", value=False),
                    dict(row, record_id="DEMO-3", operator_id="common", source_id="TEST-2"),
                    dict(row, record_id="DEMO-4", status="provisional",
                         pending_reason="未定", valid_from=None)]:
            with self.subTest(bad=bad), self.assertRaisesRegex(ValueError, "重複"):
                catalog.register(bad, write=True)
        self.assertEqual(read_json(self.company / "verified.json"), [row])
        self.assertEqual(read_json(self.company / "provisional.json"), [])

    def test_source_ids_scope_and_authority(self):
        catalog = Catalog(self.root)
        for sid in ("S007", "UNKNOWN", "TEST-2", "TEST-3"):
            with self.subTest(sid=sid), self.assertRaisesRegex(ValueError, "出典|公式"):
                catalog.register(fact(source_id=sid))
        save(self.registry, [source(type="secondary")])
        with self.assertRaisesRegex(ValueError, "公式"):
            Catalog(self.root).register(fact())

    def test_invalid_fields_and_dates(self):
        catalog = Catalog(self.root)
        for change in ({"valid_from": None}, {"valid_from": "2025-02-29"},
                       {"valid_to": "2024-12-31"}, {"checked_at": "2025-06-02"},
                       {"updated_at": "2025-05-30"}, {"updated_at": "9999-12-31"},
                       {"status": "provisional"}, {"pending_reason": "確認待ち"},
                       {"operator_id": "../../example"}, {"value": None},
                       {"operator_id": "common", "source_id": "TEST-2", "kind": "route"},
                       {"unexpected": 0}, {"locator": " "}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                catalog.register(fact(**change))

    def test_bad_registry(self):
        for rows in ([source(), source(url="https://example.invalid/other")],
                     [source(), source("NEW", url=source()["url"])],
                     [source(checked_at="9999-01-01")],
                     [source(url="https://user:password@example.invalid/path")]):
            save(self.registry, rows)
            with self.subTest(rows=rows), self.assertRaises(ValueError):
                Catalog(self.root)

    def test_wrong_file_or_missing_file(self):
        path = self.company / "provisional.json"
        save(path, [fact()])
        with self.assertRaisesRegex(ValueError, "状態"):
            Catalog(self.root)
        path.unlink()
        with self.assertRaises(FileNotFoundError):
            Catalog(self.root)

    def test_malformed_json(self):
        for raw in ('{"x": 1, "x": 2}', '[NaN]', '[1e999]', '[] garbage', '{}'):
            self.registry.write_text(raw, encoding="utf-8")
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                Catalog(self.root)

    def test_invalid_query(self):
        catalog = Catalog(self.root)
        for operator, on in [("jr-unknown", "2025-01-01"), ("jr-central", "2025-02-29"),
                             ("jr-central", "20250101")]:
            with self.assertRaises(ValueError):
                catalog.query(operator, on)

    def test_fare_and_time_types(self):
        catalog = Catalog(self.root)
        fare = fact(subject_id="jr:A", kind="fare", attribute="amount_yen", value=100,
                    conditions={"from": "jr:A", "to": "jr:B", "via": "jr:DEMO",
                                "passenger": "adult", "ticket": "paper"})
        event = fact(kind="timetable", attribute="arrival", value="00:04",
                     conditions={"calendar": "weekday", "service_id": "jr:T", "day_offset": "1"})
        for row in [fare, event]:
            catalog.register(row)
        for bad in [dict(fare, value=-1), dict(fare, value=0.5), dict(fare, conditions={}),
                    dict(event, value="24:04"), dict(event, conditions={}),
                    fact(kind="route", attribute="line_origin_km", value=-1)]:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                catalog.register(bad)
        catalog.register(event, write=True)
        other = dict(event, record_id="DEMO-2", conditions=dict(event["conditions"], day_offset="0"))
        with self.assertRaisesRegex(ValueError, "重複"):
            catalog.register(other)

    def test_external_edit_is_not_overwritten(self):
        catalog = Catalog(self.root)
        path = self.company / "verified.json"
        save(path, [fact("DEMO-2")])
        with self.assertRaisesRegex(ValueError, "変更"):
            catalog.register(fact(), write=True)
        self.assertEqual(read_json(path), [fact("DEMO-2")])

    def test_fare_ambiguity_and_invalid_origin(self):
        from analysis.fares import compare
        catalog = Catalog(self.root)
        cond = {"from": "jr:A", "to": "jr:B", "passenger": "adult",
                "via": "jr:LINE-1", "ticket": "paper"}
        row = fact(subject_id="jr:A", kind="fare", attribute="amount_yen",
                   conditions=cond, value=200)
        with self.assertRaisesRegex(ValueError, "発駅"):
            catalog.register(dict(row, subject_id="jr:OTHER"))
        catalog.register(row, write=True)
        catalog.register(dict(row, record_id="DEMO-2", value=190,
                              conditions=dict(cond, via="jr:LINE-2")), write=True)
        result = compare(catalog, "jr-central", "2025-01-01", "jr:A", "jr:B")
        self.assertEqual(result["through"]["status"], "ambiguous")
        self.assertIsNone(result["through"]["amount_yen"])
