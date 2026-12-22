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
