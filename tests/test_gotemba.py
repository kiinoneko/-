"""Source-dated Gotemba Line first section."""
from unittest import TestCase
from analysis.catalog import Catalog
from analysis.routes import trace


class GotembaTest(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog = Catalog()

    def test_first_section(self):
        result = trace(self.catalog, "jr-central", "2026-12-22",
                       "jr:JRS-000254", "jr:JRS-000263", ["jr:JRC-GOTEMBA"])
        self.assertEqual(result["status"], "matched")
        self.assertEqual(
            [(s["station_id"], s["name"]) for s in result["stations"]],
            list(zip([f"jr:JRS-{n:06d}" for n in range(254, 264)],
                     "国府津 下曽我 上大井 相模金子 松田 東山北 山北 谷峨 駿河小山 足柄".split()))
        )
        for i in range(10):
            self.assertEqual(self.catalog.records[f"JRC-CB-{254+i}-NUMBER"]["value"],
                             f"CB{i:02}")
        self.assertEqual(self.catalog.records["JRC-CB-ROUTE-LENGTH-KM"]["value"], 60.2)

    def test_kozu_boundary(self):
        record = self.catalog.records["JRC-CB-254-BOUNDARY"]
        self.assertEqual(record["value"], "jr-east")
        self.assertEqual(record["subject_id"], "jr:JRS-000254")
        self.assertEqual(record["source_id"], "S134")

    def test_observation_dates(self):
        for day in ("2026-12-21", "2026-12-23"):
            with self.subTest(day=day):
                result = trace(self.catalog, "jr-central", day,
                               "jr:JRS-000254", "jr:JRS-000263", ["jr:JRC-GOTEMBA"])
                self.assertEqual(result["status"], "no_data")

    def test_complete_line(self):
        result = trace(self.catalog, "jr-central", "2026-12-22",
                       "jr:JRS-000254", "jr:JRS-000012", ["jr:JRC-GOTEMBA"])
        self.assertEqual(result["status"], "matched")
        self.assertEqual(len(result["stations"]), 19)
        self.assertEqual(
            [(s["station_id"], s["name"]) for s in result["stations"][10:]],
            list(zip([f"jr:JRS-{n:06d}" for n in [*range(264, 272), 12]],
                     "御殿場 南御殿場 富士岡 岩波 裾野 長泉なめり 下土狩 大岡 沼津".split()))
        )
        self.assertEqual(self.catalog.records["JRC-CB-COUNT"]["value"], 19)
        for i, n in enumerate([*range(264, 272), 12], 10):
            self.assertEqual(self.catalog.records[f"JRC-CB-{n}-NUMBER"]["value"],
                             f"CB{i:02}")

    def test_numazu_connections_and_date_limits(self):
        for rid, line, other in [
            ("JRC-CB-12-LINK", "jr:JRC-GOTEMBA", "jr:JRC-002"),
            ("JRC-CB-12-CA-LINK", "jr:JRC-002", "jr:JRC-GOTEMBA"),
        ]:
            row = self.catalog.records[rid]
            self.assertEqual(row["subject_id"], "jr:JRS-000012")
            self.assertEqual(row["conditions"], {"route_id": line, "to": other})
            self.assertEqual(row["value"], other)
        for day in ("2026-12-21", "2026-12-23"):
            with self.subTest(day=day):
                self.assertEqual(trace(self.catalog, "jr-central", day,
                                       "jr:JRS-000254", "jr:JRS-000012",
                                       ["jr:JRC-GOTEMBA"])["status"], "no_data")
        self.assertEqual(trace(self.catalog, "jr-central", "2026-12-22",
                               "jr:JRS-000254", "jr:JRS-000011",
                               ["jr:JRC-GOTEMBA", "jr:JRC-002"])["status"], "no_data")
