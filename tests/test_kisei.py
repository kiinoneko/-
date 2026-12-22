"""Verify the first source-dated Kisei section and shared station references."""
from unittest import TestCase
from analysis.catalog import Catalog
from analysis.routes import trace


class KiseiTest(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog = Catalog()

    def test_kameyama_to_taki(self):
        result = trace(self.catalog, "jr-central", "2026-12-22",
                       "jr:JRS-000108", "jr:JRS-000199", ["jr:JRC-KISEI"])
        self.assertEqual(result["status"], "matched")
        self.assertEqual([s["name"] for s in result["stations"]],
                         "亀山 下庄 一身田 津 阿漕 高茶屋 六軒 松阪 徳和 多気".split())
        self.assertEqual([s["station_id"] for s in result["stations"]],
                         ["jr:JRS-000108", "jr:JRS-000192", "jr:JRS-000193",
                          "ise:tsu", *[f"jr:JRS-{n:06d}" for n in range(194, 200)]])
        self.assertEqual(self.catalog.records["JRC-KSE-ROUTE-LENGTH-KM"]["value"], 180.2)
        for key in ("108", "192", "193", "TSU", "194", "195", "196", "197", "198", "199"):
            self.assertEqual(self.catalog.records[f"JRC-KSE-{key}-NUMBERING-STATUS"]["value"],
                             "not_shown")

    def test_connections_without_unverified_cross_route_trace(self):
        for key, value in (("108-LINK-OUT", "jr:JRC-003"),
                           ("108-LINK-IN", "jr:JRC-KISEI"),
                           ("TSU-LINK-ISE", "ise:ise"),
                           ("197-LINK", "jr:JRC-MEISHO"),
                           ("199-LINK", "jr:JRC-SANGU")):
            self.assertEqual(self.catalog.records[f"JRC-KSE-{key}"]["value"], value)
        result = trace(self.catalog, "jr-central", "2026-12-22",
                       "jr:JRS-000076", "jr:JRS-000199", ["jr:JRC-003", "jr:JRC-KISEI"])
        self.assertEqual(result["status"], "no_data")

    def test_observation_dates_not_extended(self):
        for day in ("2026-12-21", "2026-12-23"):
            with self.subTest(day=day):
                result = trace(self.catalog, "jr-central", day,
                               "jr:JRS-000108", "jr:JRS-000199", ["jr:JRC-KISEI"])
                self.assertEqual(result["status"], "no_data")

    def test_second_section_continuous_from_kameyama(self):
        result = trace(self.catalog, "jr-central", "2026-12-22",
                       "jr:JRS-000108", "jr:JRS-000209", ["jr:JRC-KISEI"])
        self.assertEqual(result["status"], "matched")
        self.assertEqual(len(result["stations"]), 20)
        self.assertEqual(
            [(s["station_id"], s["name"]) for s in result["stations"][9:]],
            list(zip([f"jr:JRS-{n:06d}" for n in range(199, 210)],
                     "多気 相可 佐奈 栃原 川添 三瀬谷 滝原 阿曽 伊勢柏崎 大内山 梅ケ谷".split())),
        )
        for n in range(200, 210):
            self.assertEqual(self.catalog.records[f"JRC-KSE-{n}-NUMBERING-STATUS"]["value"],
                             "not_shown")

    def test_second_section_no_other_dates(self):
        for day in ("2026-12-21", "2026-12-23"):
            with self.subTest(day=day):
                result = trace(self.catalog, "jr-central", day,
                               "jr:JRS-000199", "jr:JRS-000209", ["jr:JRC-KISEI"])
                self.assertEqual(result["status"], "no_data")

    def test_third_section_continuous_from_kameyama(self):
        result = trace(self.catalog, "jr-central", "2026-12-22",
                       "jr:JRS-000108", "jr:JRS-000219", ["jr:JRC-KISEI"])
        self.assertEqual(result["status"], "matched")
        self.assertEqual(len(result["stations"]), 30)
        self.assertEqual(
            [(s["station_id"], s["name"]) for s in result["stations"][19:]],
            list(zip([f"jr:JRS-{n:06d}" for n in range(209, 220)],
                     "梅ケ谷 紀伊長島 三野瀬 船津 相賀 尾鷲 大曽根浦 九鬼 三木里 賀田 二木島".split())),
        )
        for n in range(210, 220):
            self.assertEqual(self.catalog.records[f"JRC-KSE-{n}-NUMBERING-STATUS"]["value"],
                             "not_shown")

    def test_third_section_no_other_dates(self):
        for day in ("2026-12-21", "2026-12-23"):
            with self.subTest(day=day):
                result = trace(self.catalog, "jr-central", day,
                               "jr:JRS-000209", "jr:JRS-000219", ["jr:JRC-KISEI"])
                self.assertEqual(result["status"], "no_data")

    def test_complete_jr_central_section(self):
        result = trace(self.catalog, "jr-central", "2026-12-22",
                       "jr:JRS-000108", "jr:JRS-000230", ["jr:JRC-KISEI"])
        self.assertEqual(result["status"], "matched")
        self.assertEqual(len(result["stations"]), 41)
        self.assertEqual(len({s["station_id"] for s in result["stations"]}), 41)
        self.assertEqual(
            [(s["station_id"], s["name"]) for s in result["stations"][29:]],
            list(zip([f"jr:JRS-{n:06d}" for n in range(219, 231)],
                     "二木島 新鹿 波田須 大泊 熊野市 有井 神志山 紀伊市木 阿田和 紀伊井田 鵜殿 新宮".split())),
        )
        self.assertEqual(self.catalog.records["JRC-KSE-230-BOUNDARY"]["value"], "jr-west")
        self.assertEqual(self.catalog.records["JRC-KSE-230-BOUNDARY"]["source_id"], "S131")
        self.assertEqual(self.catalog.records["JRC-KSE-COUNT"]["value"], 41)
        for n in range(220, 231):
            self.assertEqual(self.catalog.records[f"JRC-KSE-{n}-NUMBERING-STATUS"]["value"],
                             "not_shown")

    def test_complete_section_no_other_dates(self):
        for day in ("2026-12-21", "2026-12-23"):
            with self.subTest(day=day):
                result = trace(self.catalog, "jr-central", day,
                               "jr:JRS-000108", "jr:JRS-000230", ["jr:JRC-KISEI"])
                self.assertEqual(result["status"], "no_data")
