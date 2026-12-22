"""Verify the source-dated Taita Line and shared station IDs."""
from unittest import TestCase

from analysis.catalog import Catalog
from analysis.routes import trace


class TaitaTest(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog = Catalog()

    def test_full_station_order(self):
        result = trace(self.catalog, "jr-central", "2026-12-22",
                       "jr:JRS-000123", "jr:JRS-000157", ["jr:JRC-TAITA"])
        self.assertEqual(result["status"], "matched")
        self.assertEqual(
            [(s["station_id"], s["name"]) for s in result["stations"]],
            list(zip([f"jr:JRS-{n:06d}" for n in [123, *range(186, 192), 157]],
                     "多治見 小泉 根本 姫 下切 可児 美濃川合 美濃太田".split())),
        )
        self.assertEqual(
            [self.catalog.records[f"JRC-TTA-{n}-NUMBER"]["value"]
             for n in [123, *range(186, 192), 157]],
            [f"CI{i:02d}" for i in range(7, -1, -1)],
        )
        self.assertEqual(self.catalog.records["JRC-TTA-COUNT"]["value"], 8)
        self.assertEqual(self.catalog.records["JRC-TTA-ROUTE-LENGTH-KM"]["value"], 17.8)

    def test_shared_mino_ota_with_takayama(self):
        result = trace(self.catalog, "jr-central", "2026-12-22",
                       "jr:JRS-000123", "jr:JRS-000082",
                       ["jr:JRC-TAITA", "jr:JRC-TAKAYAMA"])
        self.assertEqual(result["status"], "matched")
        self.assertEqual(result["junctions"], ["jr:JRS-000157"])
        self.assertEqual(len(result["stations"]), 15)
        self.assertEqual(sum(s["station_id"] == "jr:JRS-000157"
                             for s in result["stations"]), 1)
        self.assertEqual(set(result["connection_ids"]),
                         {"JRC-TTA-157-LINK-OUT", "JRC-TTA-157-LINK-IN"})

    def test_no_cross_date_interpolation(self):
        for day in ("2026-12-21", "2026-12-23"):
            with self.subTest(day=day):
                result = trace(self.catalog, "jr-central", day,
                               "jr:JRS-000123", "jr:JRS-000157", ["jr:JRC-TAITA"])
                self.assertEqual(result["status"], "no_data")

    def test_chuo_sequence_not_carried_forward(self):
        result = trace(self.catalog, "jr-central", "2026-12-22",
                       "jr:JRS-000157", "jr:JRS-000076",
                       ["jr:JRC-TAITA", "jr:JRC-CHUO"])
        self.assertEqual(result["status"], "no_data")
