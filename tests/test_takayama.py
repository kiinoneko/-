"""Verify the first, source-dated Takayama Line section."""
from unittest import TestCase

from analysis.catalog import Catalog
from analysis.routes import trace


class TakayamaTest(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog = Catalog()

    def test_gifu_to_mino_ota_station_order_and_source(self):
        result = trace(self.catalog, "jr-central", "2026-12-22",
                       "jr:JRS-000082", "jr:JRS-000157", ["jr:JRC-TAKAYAMA"])
        self.assertEqual(result["status"], "matched")
        self.assertEqual(
            [(row["station_id"], row["name"]) for row in result["stations"]],
            list(zip(
                [f"jr:JRS-{n:06d}" for n in [82, *range(151, 158)]],
                "岐阜 長森 那加 蘇原 各務ケ原 鵜沼 坂祝 美濃太田".split(),
            )),
        )
        self.assertEqual([row["source_id"] for row in result["sources"]], ["S129"])

    def test_observation_is_not_extended_to_other_dates(self):
        for day in ("2026-12-21", "2026-12-23"):
            with self.subTest(day=day):
                result = trace(self.catalog, "jr-central", day,
                               "jr:JRS-000082", "jr:JRS-000157", ["jr:JRC-TAKAYAMA"])
                self.assertEqual(result["status"], "no_data")
