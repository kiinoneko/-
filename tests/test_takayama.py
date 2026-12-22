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

    def test_extension_from_gifu_connects_at_mino_ota(self):
        result = trace(self.catalog, "jr-central", "2026-12-22",
                       "jr:JRS-000082", "jr:JRS-000166", ["jr:JRC-TAKAYAMA"])
        self.assertEqual(result["status"], "matched")
        self.assertEqual(len(result["stations"]), 17)
        self.assertEqual(
            [(row["station_id"], row["name"]) for row in result["stations"][7:]],
            list(zip(
                [f"jr:JRS-{n:06d}" for n in range(157, 167)],
                "美濃太田 古井 中川辺 下麻生 上麻生 白川口 下油井 飛騨金山 焼石 下呂".split(),
            )),
        )
        self.assertEqual([row["source_id"] for row in result["sources"]], ["S129"])

    def test_extension_does_not_fill_other_dates(self):
        for day in ("2026-12-21", "2026-12-23"):
            with self.subTest(day=day):
                result = trace(self.catalog, "jr-central", day,
                               "jr:JRS-000157", "jr:JRS-000166", ["jr:JRC-TAKAYAMA"])
                self.assertEqual(result["status"], "no_data")

    def test_extension_from_gifu_connects_at_gero(self):
        result = trace(self.catalog, "jr-central", "2026-12-22",
                       "jr:JRS-000082", "jr:JRS-000175", ["jr:JRC-TAKAYAMA"])
        self.assertEqual(result["status"], "matched")
        self.assertEqual(len(result["stations"]), 26)
        self.assertEqual(
            [(row["station_id"], row["name"]) for row in result["stations"][16:]],
            list(zip(
                [f"jr:JRS-{n:06d}" for n in range(166, 176)],
                "下呂 禅昌寺 飛騨萩原 上呂 飛騨宮田 飛騨小坂 渚 久々野 飛騨一ノ宮 高山".split(),
            )),
        )
        self.assertEqual([row["source_id"] for row in result["sources"]], ["S129"])

    def test_takayama_extension_does_not_fill_other_dates(self):
        for day in ("2026-12-21", "2026-12-23"):
            with self.subTest(day=day):
                result = trace(self.catalog, "jr-central", day,
                               "jr:JRS-000166", "jr:JRS-000175", ["jr:JRC-TAKAYAMA"])
                self.assertEqual(result["status"], "no_data")

    def test_full_jr_central_station_order_and_boundary(self):
        result = trace(self.catalog, "jr-central", "2026-12-22",
                       "jr:JRS-000082", "jr:JRS-000185", ["jr:JRC-TAKAYAMA"])
        self.assertEqual(result["status"], "matched")
        self.assertEqual(len(result["stations"]), 36)
        self.assertEqual(len({row["station_id"] for row in result["stations"]}), 36)
        self.assertEqual(
            [row["name"] for row in result["stations"][25:]],
            "高山 上枝 飛騨国府 飛騨古川 杉崎 飛騨細江 角川 坂上 打保 杉原 猪谷".split(),
        )
        self.assertEqual(self.catalog.records["JRC-TKY-185-BOUNDARY"]["value"], "jr-west")
        self.assertEqual(self.catalog.records["JRC-TKY-185-BOUNDARY"]["source_id"], "S131")
        self.assertEqual(self.catalog.records["JRC-TKY-ROUTE-LENGTH-KM"]["value"], 189.2)
        self.assertEqual(self.catalog.records["JRC-TKY-COUNT"]["value"], 36)

    def test_full_line_dates_not_extended(self):
        for day in ("2026-12-21", "2026-12-23"):
            with self.subTest(day=day):
                result = trace(self.catalog, "jr-central", day,
                               "jr:JRS-000175", "jr:JRS-000185", ["jr:JRC-TAKAYAMA"])
                self.assertEqual(result["status"], "no_data")
