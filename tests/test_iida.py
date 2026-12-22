"""Source-dated Iida Line first section."""
from unittest import TestCase
from analysis.catalog import Catalog
from analysis.routes import trace


class IidaTest(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog = Catalog()

    def test_first_section(self):
        result = trace(self.catalog, "jr-central", "2026-12-22",
                       "jr:JRS-000051", "jr:JRS-000318", ["jr:JRC-IIDA"])
        self.assertEqual(result["status"], "matched")
        self.assertEqual(
            [(s["station_id"], s["name"]) for s in result["stations"]],
            list(zip([f"jr:JRS-{n:06d}" for n in [51, *range(310, 319)]],
                     "豊橋 船町 下地 小坂井 牛久保 豊川 三河一宮 長山 江島 東上".split()))
        )
        for i, n in enumerate([51, *range(310, 315)]):
            self.assertEqual(self.catalog.records[f"JRC-CD-{n}-NUMBER"]["value"],
                             f"CD{i:02}")
        for n in range(315, 319):
            self.assertEqual(self.catalog.records[f"JRC-CD-{n}-NUMBERING-STATUS"]["value"],
                             "not_shown")
        self.assertEqual(self.catalog.records["JRC-CD-ROUTE-LENGTH-KM"]["value"], 195.7)

    def test_toyohashi_connections(self):
        for rid, line, other in [
            ("JRC-CD-51-LINK", "jr:JRC-IIDA", "jr:JRC-002"),
            ("JRC-CD-51-CA-LINK", "jr:JRC-002", "jr:JRC-IIDA"),
            ("JRC-CD-51-MEITETSU-LINK", "jr:JRC-IIDA", "meitetsu:nagoya"),
            ("JRC-CD-51-SHINKANSEN-LINK", "jr:JRC-IIDA", "jr:JRC-TOKAIDO-SHINKANSEN"),
        ]:
            row = self.catalog.records[rid]
            self.assertEqual(row["subject_id"], "jr:JRS-000051")
            self.assertEqual(row["conditions"], {"route_id": line, "to": other})
            self.assertEqual(row["value"], other)
        self.assertEqual(self.catalog.records["JRC-CD-51-SHARED"]["source_id"], "S052")
        self.assertEqual(trace(self.catalog, "jr-central", "2026-12-22",
                               "jr:JRS-000318", "jr:JRS-000012",
                               ["jr:JRC-IIDA", "jr:JRC-002"])["status"], "no_data")

    def test_observation_dates(self):
        for day in ("2026-12-21", "2026-12-23"):
            with self.subTest(day=day):
                result = trace(self.catalog, "jr-central", day,
                               "jr:JRS-000051", "jr:JRS-000318", ["jr:JRC-IIDA"])
                self.assertEqual(result["status"], "no_data")

    def test_second_section(self):
        result = trace(self.catalog, "jr-central", "2026-12-22",
                       "jr:JRS-000051", "jr:JRS-000327", ["jr:JRC-IIDA"])
        self.assertEqual(result["status"], "matched")
        self.assertEqual(len(result["stations"]), 19)
        self.assertEqual(
            [(s["station_id"], s["name"]) for s in result["stations"][10:]],
            list(zip([f"jr:JRS-{n:06d}" for n in range(319, 328)],
                     "野田城 新城 東新町 茶臼山 三河東郷 大海 鳥居 長篠城 本長篠".split()))
        )
        for n in range(319, 328):
            self.assertEqual(self.catalog.records[f"JRC-CD-{n}-NUMBERING-STATUS"]["value"],
                             "not_shown")

    def test_second_section_observation_dates(self):
        for day in ("2026-12-21", "2026-12-23"):
            with self.subTest(day=day):
                result = trace(self.catalog, "jr-central", day,
                               "jr:JRS-000051", "jr:JRS-000327", ["jr:JRC-IIDA"])
                self.assertEqual(result["status"], "no_data")

    def test_third_section(self):
        result = trace(self.catalog, "jr-central", "2026-12-22",
                       "jr:JRS-000051", "jr:JRS-000337", ["jr:JRC-IIDA"])
        self.assertEqual(result["status"], "matched")
        self.assertEqual(len(result["stations"]), 29)
        self.assertEqual(
            [(s["station_id"], s["name"]) for s in result["stations"][19:]],
            list(zip([f"jr:JRS-{n:06d}" for n in range(328, 338)],
                     "三河大野 湯谷温泉 三河槙原 柿平 三河川合 池場 東栄 出馬 上市場 浦川".split()))
        )
        for n in range(328, 338):
            self.assertEqual(self.catalog.records[f"JRC-CD-{n}-NUMBERING-STATUS"]["value"],
                             "not_shown")

    def test_third_section_observation_dates(self):
        for day in ("2026-12-21", "2026-12-23"):
            with self.subTest(day=day):
                result = trace(self.catalog, "jr-central", day,
                               "jr:JRS-000051", "jr:JRS-000337", ["jr:JRC-IIDA"])
                self.assertEqual(result["status"], "no_data")

    def test_fourth_section(self):
        result = trace(self.catalog, "jr-central", "2026-12-22",
                       "jr:JRS-000051", "jr:JRS-000347", ["jr:JRC-IIDA"])
        self.assertEqual(result["status"], "matched")
        self.assertEqual(len(result["stations"]), 39)
        self.assertEqual(
            [(s["station_id"], s["name"]) for s in result["stations"][29:]],
            list(zip([f"jr:JRS-{n:06d}" for n in range(338, 348)],
                     "早瀬 下川合 中部天竜 佐久間 相月 城西 向市場 水窪 大嵐 小和田".split()))
        )
        for n in range(338, 348):
            self.assertEqual(self.catalog.records[f"JRC-CD-{n}-NUMBERING-STATUS"]["value"],
                             "not_shown")

    def test_fourth_section_observation_dates(self):
        for day in ("2026-12-21", "2026-12-23"):
            with self.subTest(day=day):
                result = trace(self.catalog, "jr-central", day,
                               "jr:JRS-000051", "jr:JRS-000347", ["jr:JRC-IIDA"])
                self.assertEqual(result["status"], "no_data")

    def test_fifth_section(self):
        result = trace(self.catalog, "jr-central", "2026-12-22",
                       "jr:JRS-000051", "jr:JRS-000357", ["jr:JRC-IIDA"])
        self.assertEqual(result["status"], "matched")
        self.assertEqual(len(result["stations"]), 49)
        self.assertEqual(
            [(s["station_id"], s["name"]) for s in result["stations"][39:]],
            list(zip([f"jr:JRS-{n:06d}" for n in range(348, 358)],
                     "中井侍 伊那小沢 鶯巣 平岡 為栗 温田 田本 門島 唐笠 金野".split()))
        )
        for n in range(348, 358):
            self.assertEqual(self.catalog.records[f"JRC-CD-{n}-NUMBERING-STATUS"]["value"],
                             "not_shown")

    def test_fifth_section_observation_dates(self):
        for day in ("2026-12-21", "2026-12-23"):
            with self.subTest(day=day):
                result = trace(self.catalog, "jr-central", day,
                               "jr:JRS-000051", "jr:JRS-000357", ["jr:JRC-IIDA"])
                self.assertEqual(result["status"], "no_data")
