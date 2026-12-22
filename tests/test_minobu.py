"""Source-dated Minobu Line first section."""
from unittest import TestCase
from analysis.catalog import Catalog
from analysis.routes import trace


class MinobuTest(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog = Catalog()

    def test_first_section(self):
        result = trace(self.catalog, "jr-central", "2026-12-22",
                       "jr:JRS-000017", "jr:JRS-000280", ["jr:JRC-MINOBU"])
        self.assertEqual(result["status"], "matched")
        self.assertEqual(
            [(s["station_id"], s["name"]) for s in result["stations"]],
            list(zip([f"jr:JRS-{n:06d}" for n in [17, *range(272, 281)]],
                     "富士 柚木 竪堀 入山瀬 富士根 源道寺 富士宮 西富士宮 沼久保 芝川".split()))
        )
        for i, n in enumerate([17, *range(272, 279)]):
            self.assertEqual(self.catalog.records[f"JRC-CC-{n}-NUMBER"]["value"],
                             f"CC{i:02}")
        for n in (279, 280):
            self.assertEqual(self.catalog.records[f"JRC-CC-{n}-NUMBERING-STATUS"]["value"],
                             "not_shown")
        self.assertEqual(self.catalog.records["JRC-CC-ROUTE-LENGTH-KM"]["value"], 88.4)

    def test_fuji_connection(self):
        for rid, line, other in [
            ("JRC-CC-17-LINK", "jr:JRC-MINOBU", "jr:JRC-002"),
            ("JRC-CC-17-CA-LINK", "jr:JRC-002", "jr:JRC-MINOBU"),
        ]:
            row = self.catalog.records[rid]
            self.assertEqual(row["subject_id"], "jr:JRS-000017")
            self.assertEqual(row["conditions"], {"route_id": line, "to": other})
            self.assertEqual(row["value"], other)
        self.assertEqual(trace(self.catalog, "jr-central", "2026-12-22",
                               "jr:JRS-000280", "jr:JRS-000012",
                               ["jr:JRC-MINOBU", "jr:JRC-002"])["status"], "no_data")

    def test_observation_dates(self):
        for day in ("2026-12-21", "2026-12-23"):
            with self.subTest(day=day):
                result = trace(self.catalog, "jr-central", day,
                               "jr:JRS-000017", "jr:JRS-000280", ["jr:JRC-MINOBU"])
                self.assertEqual(result["status"], "no_data")

    def test_second_section(self):
        result = trace(self.catalog, "jr-central", "2026-12-22",
                       "jr:JRS-000017", "jr:JRS-000290", ["jr:JRC-MINOBU"])
        self.assertEqual(result["status"], "matched")
        self.assertEqual(len(result["stations"]), 20)
        self.assertEqual(
            [(s["station_id"], s["name"]) for s in result["stations"][10:]],
            list(zip([f"jr:JRS-{n:06d}" for n in range(281, 291)],
                     "稲子 十島 井出 寄畑 内船 甲斐大島 身延 塩之沢 波高島 下部温泉".split()))
        )
        for n in range(281, 291):
            self.assertEqual(self.catalog.records[f"JRC-CC-{n}-NUMBERING-STATUS"]["value"],
                             "not_shown")

    def test_second_section_observation_dates(self):
        for day in ("2026-12-21", "2026-12-23"):
            with self.subTest(day=day):
                result = trace(self.catalog, "jr-central", day,
                               "jr:JRS-000017", "jr:JRS-000290", ["jr:JRC-MINOBU"])
                self.assertEqual(result["status"], "no_data")

    def test_third_section(self):
        result = trace(self.catalog, "jr-central", "2026-12-22",
                       "jr:JRS-000017", "jr:JRS-000300", ["jr:JRC-MINOBU"])
        self.assertEqual(result["status"], "matched")
        self.assertEqual(len(result["stations"]), 30)
        self.assertEqual(
            [(s["station_id"], s["name"]) for s in result["stations"][20:]],
            list(zip([f"jr:JRS-{n:06d}" for n in range(291, 301)],
                     "甲斐常葉 市ノ瀬 久那土 甲斐岩間 落居 鰍沢口 市川大門 市川本町 芦川 甲斐上野".split()))
        )
        for n in range(291, 301):
            self.assertEqual(self.catalog.records[f"JRC-CC-{n}-NUMBERING-STATUS"]["value"],
                             "not_shown")

    def test_third_section_observation_dates(self):
        for day in ("2026-12-21", "2026-12-23"):
            with self.subTest(day=day):
                result = trace(self.catalog, "jr-central", day,
                               "jr:JRS-000017", "jr:JRS-000300", ["jr:JRC-MINOBU"])
                self.assertEqual(result["status"], "no_data")

    def test_complete_line(self):
        result = trace(self.catalog, "jr-central", "2026-12-22",
                       "jr:JRS-000017", "jr:JRS-000309", ["jr:JRC-MINOBU"])
        self.assertEqual(result["status"], "matched")
        self.assertEqual(len(result["stations"]), 39)
        self.assertEqual(
            [(s["station_id"], s["name"]) for s in result["stations"][30:]],
            list(zip([f"jr:JRS-{n:06d}" for n in range(301, 310)],
                     "東花輪 小井川 常永 国母 甲斐住吉 南甲府 善光寺 金手 甲府".split()))
        )
        self.assertEqual(self.catalog.records["JRC-CC-COUNT"]["value"], 39)
        for n in range(301, 310):
            self.assertEqual(self.catalog.records[f"JRC-CC-{n}-NUMBERING-STATUS"]["value"],
                             "not_shown")

    def test_kofu_boundary_and_observation_dates(self):
        row = self.catalog.records["JRC-CC-309-BOUNDARY"]
        self.assertEqual(row["subject_id"], "jr:JRS-000309")
        self.assertEqual(row["value"], "jr-east")
        self.assertEqual(row["source_id"], "S135")
        for day in ("2026-12-21", "2026-12-23"):
            with self.subTest(day=day):
                result = trace(self.catalog, "jr-central", day,
                               "jr:JRS-000017", "jr:JRS-000309", ["jr:JRC-MINOBU"])
                self.assertEqual(result["status"], "no_data")
