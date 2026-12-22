"""Verify source-dated Meisho Line first section and shared Matsusaka."""
from unittest import TestCase
from analysis.catalog import Catalog
from analysis.routes import trace


class MeishoTest(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog = Catalog()

    def test_first_section(self):
        result = trace(self.catalog, "jr-central", "2026-12-22",
                       "jr:JRS-000197", "jr:JRS-000246", ["jr:JRC-MEISHO"])
        self.assertEqual(result["status"], "matched")
        self.assertEqual(
            [(s["station_id"], s["name"]) for s in result["stations"]],
            list(zip([f"jr:JRS-{n:06d}" for n in [197, *range(240, 247)]],
                     "松阪 上ノ庄 権現前 伊勢八太 一志 井関 伊勢大井 伊勢川口".split())),
        )
        self.assertEqual(self.catalog.records["JRC-MSH-ROUTE-LENGTH-KM"]["value"], 43.5)
        for n in [197, *range(240, 247)]:
            self.assertEqual(self.catalog.records[f"JRC-MSH-{n}-NUMBERING-STATUS"]["value"],
                             "not_shown")

    def test_kisei_connection_at_matsusaka(self):
        result = trace(self.catalog, "jr-central", "2026-12-22",
                       "jr:JRS-000108", "jr:JRS-000246",
                       ["jr:JRC-KISEI", "jr:JRC-MEISHO"])
        self.assertEqual(result["status"], "matched")
        self.assertEqual(result["junctions"], ["jr:JRS-000197"])
        self.assertEqual(len(result["stations"]), 15)
        self.assertEqual(sum(s["station_id"] == "jr:JRS-000197" for s in result["stations"]), 1)
        self.assertEqual(set(result["connection_ids"]), {"JRC-KSE-197-LINK", "JRC-MSH-197-LINK"})

    def test_observation_is_not_extended(self):
        for day in ("2026-12-21", "2026-12-23"):
            with self.subTest(day=day):
                result = trace(self.catalog, "jr-central", day,
                               "jr:JRS-000197", "jr:JRS-000246", ["jr:JRC-MEISHO"])
                self.assertEqual(result["status"], "no_data")

    def test_complete_line_and_connection(self):
        result = trace(self.catalog, "jr-central", "2026-12-22",
                       "jr:JRS-000197", "jr:JRS-000253", ["jr:JRC-MEISHO"])
        self.assertEqual(result["status"], "matched")
        self.assertEqual(len(result["stations"]), 15)
        self.assertEqual(
            [(s["station_id"], s["name"]) for s in result["stations"][7:]],
            list(zip([f"jr:JRS-{n:06d}" for n in range(246, 254)],
                     "伊勢川口 関ノ宮 家城 伊勢竹原 伊勢鎌倉 伊勢八知 比津 伊勢奥津".split())),
        )
        self.assertEqual(self.catalog.records["JRC-MSH-COUNT"]["value"], 15)
        for n in range(247, 254):
            self.assertEqual(self.catalog.records[f"JRC-MSH-{n}-NUMBERING-STATUS"]["value"],
                             "not_shown")
        cross = trace(self.catalog, "jr-central", "2026-12-22",
                      "jr:JRS-000108", "jr:JRS-000253", ["jr:JRC-KISEI", "jr:JRC-MEISHO"])
        self.assertEqual(cross["status"], "matched")
        self.assertEqual(len(cross["stations"]), 22)
        self.assertEqual(cross["junctions"], ["jr:JRS-000197"])

    def test_complete_line_no_other_dates(self):
        for day in ("2026-12-21", "2026-12-23"):
            with self.subTest(day=day):
                result = trace(self.catalog, "jr-central", day,
                               "jr:JRS-000197", "jr:JRS-000253", ["jr:JRC-MEISHO"])
                self.assertEqual(result["status"], "no_data")
