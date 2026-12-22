"""Verify the source-dated Sangu Line and shared Taki junction."""
from unittest import TestCase
from analysis.catalog import Catalog
from analysis.routes import trace


class SanguTest(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog = Catalog()

    def test_full_station_order(self):
        result = trace(self.catalog, "jr-central", "2026-12-22",
                       "jr:JRS-000199", "jr:JRS-000239", ["jr:JRC-SANGU"])
        self.assertEqual(result["status"], "matched")
        self.assertEqual(
            [(s["station_id"], s["name"]) for s in result["stations"]],
            list(zip([f"jr:JRS-{n:06d}" for n in [199, *range(231, 240)]],
                     "多気 外城田 田丸 宮川 山田上口 伊勢市 五十鈴ケ丘 二見浦 松下 鳥羽".split())),
        )
        self.assertEqual(self.catalog.records["JRC-SGU-COUNT"]["value"], 10)
        self.assertEqual(self.catalog.records["JRC-SGU-ROUTE-LENGTH-KM"]["value"], 29.1)
        for n in [199, *range(231, 240)]:
            self.assertEqual(self.catalog.records[f"JRC-SGU-{n}-NUMBERING-STATUS"]["value"],
                             "not_shown")

    def test_kisei_connection_at_taki(self):
        result = trace(self.catalog, "jr-central", "2026-12-22",
                       "jr:JRS-000108", "jr:JRS-000239",
                       ["jr:JRC-KISEI", "jr:JRC-SANGU"])
        self.assertEqual(result["status"], "matched")
        self.assertEqual(result["junctions"], ["jr:JRS-000199"])
        self.assertEqual(len(result["stations"]), 19)
        self.assertEqual(sum(s["station_id"] == "jr:JRS-000199" for s in result["stations"]), 1)
        self.assertEqual(set(result["connection_ids"]), {"JRC-KSE-199-LINK", "JRC-SGU-199-LINK"})

    def test_observation_is_not_extended(self):
        for day in ("2026-12-21", "2026-12-23"):
            with self.subTest(day=day):
                result = trace(self.catalog, "jr-central", day,
                               "jr:JRS-000199", "jr:JRS-000239", ["jr:JRC-SANGU"])
                self.assertEqual(result["status"], "no_data")
