"""Regression cases for the 2026-12-13 pilot, including provisional distances."""

from decimal import Decimal
from unittest import TestCase

from analysis.catalog import Catalog, check_periods
from analysis.fares import compare

OP = "jr-central"
DAY = "2026-12-13"
LINE = "jr:JRC-001"


def station(number):
    return f"jr:JRS-{number:06}"


class TaketoyoTest(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog = Catalog()
        cls.rows = cls.catalog.query(OP, DAY)["records"]

    def test_line_membership_and_endpoints(self):
        route = {r["attribute"]: r["value"] for r in self.rows if r["subject_id"] == LINE}
        self.assertEqual((route["origin_id"], route["terminus_id"]), (station(1), station(10)))
        self.assertEqual((route["station_count"], route["reported_station_count"]), (10, 9))
        self.assertEqual((route["length_km"], route["fare_class"]), (19.3, "local"))
        positions = {r["subject_id"]: r["value"] for r in self.rows
                     if r["attribute"] == "sequence" and r["conditions"]["route_id"] == LINE}
        self.assertEqual(positions, {station(i): i for i in range(1, 11)})
        names = "大府 尾張森岡 緒川 石浜 東浦 亀崎 乙川 半田 東成岩 武豊".split()
        for i, name in enumerate(names, 1):
            fields = {r["attribute"]: r["value"] for r in self.rows
                      if r["subject_id"] == station(i) and r["kind"] == "station"
                      and r["conditions"].get("route_id", LINE) == LINE}
            self.assertEqual((fields["name"], fields["station_number"]), (name, f"CE{i-1:02}"))
            self.assertEqual(fields["connecting_route"], "jr:JRC-002" if i == 1 else "none")
            self.assertTrue(fields["sales_service"])

    def test_distance_differences_do_not_upgrade_sources(self):
        # Audit both ledgers together only here. The public query stays verified-only.
        values = {(r["subject_id"], r["attribute"]): Decimal(str(r["value"]))
                  for r in self.catalog.records.values()
                  if r["conditions"].get("route_id") == LINE and r["attribute"].endswith("_km")
                  and (r["valid_from"] or DAY) <= DAY <= (r["valid_to"] or DAY)}
        total = Decimal("0")
        self.assertNotIn((station(1), "previous_segment_km"), values)
        for i in range(2, 11):
            segment = values[station(i), "previous_segment_km"]
            self.assertGreater(segment, 0)
            total += segment
            self.assertEqual(values[station(i), "line_origin_km"], total)
        self.assertEqual(total, Decimal("19.3"))
        self.assertEqual(values[station(9), "converted_km"], Decimal("17.9"))
        self.assertFalse(any(r["attribute"] == "previous_segment_km" for r in self.rows
                             if r["conditions"].get("route_id") == LINE))

    def test_trip_and_splits(self):
        for a, b, amount in [(10, 1, 340), (10, 76, 780), (9, 76, 690)]:
            result = compare(self.catalog, OP, DAY, station(a), station(b))
            self.assertEqual(result["through"]["amount_yen"], amount)
        result = compare(self.catalog, OP, DAY, station(10), station(76),
                         [station(1), station(73), station(74)])
        self.assertEqual([(r["amount_yen"], r["difference_yen"]) for r in result["splits"]],
                         [(680, -100), (890, 110), (870, 90)])
        self.assertTrue({"S033", "S025", "S026"} <= {s["source_id"] for s in result["sources"]})
        self.assertTrue(all(r["status"] == "verified" for r in result["records"]))

    def test_incomplete_split_different_day_and_unverified_ic(self):
        # Higashi-Narawa to Obu is now priced. Atsuta still lacks the first leg.
        out = compare(self.catalog, OP, DAY, station(9), station(76), [station(73)])
        self.assertEqual(out["splits"][0]["unresolved"], [station(9), station(73)])
        self.assertIsNone(out["splits"][0]["amount_yen"])
        self.assertNotIn("difference_yen", out["splits"][0])
        # A second, independent observation is now available on the 14th.
        next_day = compare(self.catalog, OP, "2026-12-14", station(10), station(76))
        self.assertEqual(next_day["through"]["amount_yen"], 780)
        self.assertEqual(next_day["records"][0]["source_id"], "S090")
        for on, ticket in [("2026-12-12", "paper"), ("2026-12-15", "paper"), (DAY, "ic")]:
            out = compare(self.catalog, OP, on, station(10), station(76), ticket=ticket)
            self.assertEqual(out["through"]["status"], "no_data")
            self.assertEqual(out["sources"], [])
        with self.assertRaises(ValueError):
            compare(self.catalog, OP, DAY, station(10), station(76), [station(10)])

    def test_departure_tables(self):
        self.assertEqual(self.catalog.query(OP, "2026-03-13", station(10),
                                            kind="timetable")["records"], [])
        for cal, direct in [("weekday", "06:23"), ("weekend_holiday", "06:39")]:
            on = "2026-12-14" if cal == "weekday" else DAY
            for i, first, last in [(10, "05:24", "22:59"), (1, "05:57", "23:47")]:
                result = self.catalog.query(OP, on, station(i), kind="timetable", calendar=cal)
                slots = {r["conditions"]["role"]: r["value"] for r in result["records"]
                         if r["conditions"]["route_id"] == LINE}
                self.assertEqual((slots["first"], slots["last"]), (first, last))
                if i == 10:
                    self.assertEqual(slots["first_nagoya_direct"], direct)
        with self.assertRaises(ValueError):
            self.catalog.query(OP, DAY, calendar="weekday")

    def test_winter_pass_boundaries(self):
        for on, expected in [("2026-12-10", False), ("2026-12-11", True),
                             ("2027-01-11", True), ("2027-01-12", False)]:
            q = self.catalog.query(OP, on, "jr:RULE-18-WINTER")
            self.assertEqual(bool(q["records"]), expected)

    def test_references_periods_and_route_slots(self):
        row = self.catalog.records["JRC-ST-000001-CODE"]
        for k in ("S001", "S004", "UNKNOWN"):
            with self.assertRaisesRegex(ValueError, "公式|未登録"):
                self.catalog.register(dict(row, record_id="TEST-REF",
                                           references=[{"source_id": k, "locator": "test"}]))
        with self.assertRaisesRegex(ValueError, "観測"):
            self.catalog.register(dict(row, record_id="TEST-OBS", valid_to=None))
        for tag in ("CODE", "ORDER"):
            item = self.catalog.records["JRC-ST-000001-" + tag]
            with self.assertRaisesRegex(ValueError, "重複"):
                check_periods([item, dict(item, record_id="TEST-SLOT", subject_id=station(2))])

    def test_example_does_not_collide_with_registered_route(self):
        from analysis.catalog import ROOT, read_json
        result = self.catalog.register(read_json(ROOT / "tests/examples/route.json"))
        self.assertFalse(result["written"])
