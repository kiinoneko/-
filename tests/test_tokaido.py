"""Cross-line checks for the 2026-12-13 observations and 2026-03-14 tables."""

from collections import Counter
from decimal import Decimal
from itertools import pairwise
from unittest import TestCase

from analysis.catalog import Catalog, citations
from analysis.fares import compare
from analysis.routes import trace

DAY, OP = "2026-12-13", "jr-central"
MAIN, BRANCH, TAKETOYO = "jr:JRC-002", "jr:JRC-002-A", "jr:JRC-001"


def station(n):
    return f"jr:JRS-{n:06}"


class TokaidoTest(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog = Catalog()
        cls.rows = cls.catalog.query(OP, DAY)["records"]
        cls.main = list(map(station, [11, 109, 110, *range(12, 69), 1, *range(69, 92)]))
        cls.branch = list(map(station, (85, 111, 112)))

    def select(self, attr, line=None, rows=None):
        return [r for r in (self.rows if rows is None else rows)
                if r["attribute"] == attr and
                (line is None or r["conditions"].get("route_id") == line)]

    def test_station_coverage_and_stable_ids(self):
        all_ids = set(self.main + self.branch)
        self.assertEqual(len(all_ids), 86)
        self.assertEqual(set(self.main) & set(self.branch), {station(85)})
        for attr in ("name", "sales_service"):
            self.assertEqual(Counter(r["subject_id"] for r in self.select(attr)
                                     if r["subject_id"] in all_ids), Counter(all_ids))
        for route, ids in ((MAIN, self.main), (BRANCH, self.branch)):
            self.assertEqual({r["subject_id"]: r["value"] for r in self.select("sequence", route)},
                             {s: i for i, s in enumerate(ids, 1)})
            self.assertEqual({r["subject_id"] for r in self.select("connecting_route", route)}, set(ids))
        self.assertEqual({r["subject_id"]: r["value"] for r in self.select("station_number", MAIN)},
                         {s: f"CA{i:02}" for i, s in enumerate(self.main)})
        self.assertFalse(self.select("station_number", BRANCH))
        self.assertEqual(Counter(r["value"] for r in self.select("numbering_status", BRANCH)),
                         {"main_only": 1, "not_shown": 2})
        names = {r["subject_id"]: r["value"] for r in self.select("name")}
        self.assertEqual([names[i] for i in self.main[:4]], ["熱海", "函南", "三島", "沼津"])
        self.assertEqual([names[i] for i in self.branch], ["大垣", "荒尾", "美濃赤坂"])

    def test_infrastructure_and_boundary_stations(self):
        for line, stops, count, km, track in [(MAIN, self.main, 82, 341.3, "double"),
                                               (BRANCH, self.branch, 2, 5.0, "single")]:
            route = {r["attribute"]: r["value"] for r in self.rows
                     if r["subject_id"] == line and not r["conditions"]}
            self.assertEqual((route["origin_id"], route["terminus_id"]), (stops[0], stops[-1]))
            self.assertEqual((route["station_count"], route["reported_station_count"]),
                             (len(stops), count))
            self.assertEqual((route["length_km"], route["track_layout"]), (km, track))
            self.assertEqual((route["operator"], route["fare_class"]), (OP, "trunk"))
        self.assertEqual({r["subject_id"]: r["value"] for r in self.select("boundary_operator", MAIN)},
                         {station(11): "jr-east", station(91): "jr-west"})
        self.assertEqual({r["subject_id"]: r["value"] for r in self.select("adjacent_ic_area", MAIN)},
                         {station(11): "Suica", station(91): "ICOCA"})
        self.assertEqual({r["subject_id"] for r in self.select("station_sharing")},
                         set(map(station, (51, 61, 77, 85))))

    def test_kilometres_audit_does_not_confirm_secondary_data(self):
        both = list(self.catalog.records.values())
        for line, ids, total in [(MAIN, self.main, "341.3"), (BRANCH, self.branch, "5.0")]:
            def distances(attr):
                return {r["subject_id"]: Decimal(str(r["value"]))
                        for r in self.select(attr, line, both)}

            offset, segment = distances("section_origin_km"), distances("previous_segment_km")
            self.assertEqual(set(offset), set(ids))
            self.assertEqual(set(segment), set(ids[1:]))
            self.assertEqual(offset[ids[0]], 0)
            for left, right in pairwise(ids):
                self.assertGreater(segment[right], 0)
                self.assertEqual(offset[right] - offset[left], segment[right])
            self.assertEqual(sum(segment.values()), Decimal(total))
            self.assertEqual(len(self.select("section_origin_km", line)), 2)
            self.assertFalse(self.select("previous_segment_km", line))
            if line == MAIN:
                origin = distances("line_origin_km")
                self.assertEqual({s: origin[s] - Decimal("104.6") for s in ids}, offset)
                parts = {r["conditions"]["section_id"]: Decimal(str(r["value"]))
                         for r in self.select("section_length_km", rows=both)
                         if r["subject_id"] == MAIN}
                self.assertEqual(sum(parts.values()), Decimal(total))
                for row in self.select("section_id"):
                    if row["subject_id"] == MAIN:
                        c = row["conditions"]
                        self.assertEqual(parts[row["value"]], abs(offset[c["from"]] - offset[c["to"]]))
        self.assertFalse(any({"S001", "S002", "S046"} & set(citations(r)) for r in self.rows))

    def test_seven_sections(self):
        bounds = [(1, 76), (76, 91), (1, 51), (51, 43), (43, 26), (26, 11), (85, 112)]
        sections = [r for r in self.select("section_id") if r["subject_id"] in (MAIN, BRANCH)]
        self.assertEqual(len(sections), 7)
        self.assertEqual({r["value"]: (r["conditions"]["from"], r["conditions"]["to"])
                          for r in sections},
                         {f"{MAIN}-S{n:02}": (station(a), station(b))
                          for n, (a, b) in enumerate(bounds, 1)})

    def test_six_directional_fares_and_split_legs(self):
        for a, b, n, fare, options in [
            (10, 76, 18, 780, [(1, 680), (73, 890), (74, 870)]),
            (9, 76, 17, 690, [(1, 680)]),
            (10, 91, 33, 2310, [(1, 2030), (76, 2120)]),
            (10, 51, 28, 1340, [(1, 1330)]),
            (76, 91, 16, 1340, [(82, 1340), (85, 1460)]),
            (76, 11, 69, 4840, [(51, 4750)]),
        ]:
            with self.subTest(start=a, end=b):
                args = self.catalog, OP, DAY, station(a), station(b)
                out = compare(*args, [station(s) for s, _ in options])
                self.assertEqual(out["through"]["amount_yen"], fare)
                self.assertEqual([(s["amount_yen"], s["difference_yen"]) for s in out["splits"]],
                                 [(price, price - fare) for _, price in options])
                self.assertIsNone(compare(*args, ticket="ic")["through"]["amount_yen"])
                self.assertTrue(all(r["source_id"] == "S033" and r["status"] == "verified"
                                    for r in out["records"]))
                legs = [TAKETOYO, MAIN] if a in (9, 10) else [MAIN]
                self.assertEqual(out["records"][0]["conditions"]["via"], ">".join(legs))
                path = trace(*args, legs)
                ids = [s["station_id"] for s in path["stations"]]
                self.assertEqual((len(ids), len(set(ids))), (n, n))
                self.assertEqual((ids[0], ids[-1]), (station(a), station(b)))
                self.assertEqual(path["junctions"], [station(1)] if len(legs) == 2 else [])
                for split, _ in options:
                    self.assertIn(station(split), ids[1:-1])

    def test_trace_requires_matching_links_and_day(self):
        lines = [TAKETOYO, MAIN, BRANCH]
        args = self.catalog, OP, DAY, station(10), station(112)
        result = trace(*args, lines)
        self.assertEqual(result["junctions"], [station(1), station(85)])
        self.assertEqual(len(result["stations"]), 29)
        self.assertEqual(len(result["connection_ids"]), 4)
        self.assertEqual(trace(*args, [TAKETOYO, BRANCH])["status"], "no_data")
        self.assertEqual(trace(self.catalog, OP, "2026-12-14", *args[3:], lines)["status"], "no_data")
        with self.assertRaises(ValueError):
            trace(*args, [TAKETOYO, MAIN, MAIN])

    def test_special_fare_and_adjustments(self):
        bases = {(c["from"], c["to"]): r["value"] for r in self.select("base_yen")
                 if r["subject_id"] == "jr:RULE-SPECIAL" for c in [r["conditions"]]
                 if c["from"] in self.main and c["to"] in self.main}
        self.assertEqual(len(bases), 21)
        self.assertEqual(bases[station(74), station(76)], 170)
        self.assertEqual(bases[station(76), station(82)], 470)
        self.assertEqual(compare(self.catalog, OP, DAY, station(76), station(82))
                         ["through"]["amount_yen"], 480)
        for i in (1, 10, 76):
            row = self.catalog.records[f"JRC-FARE-{i:03}-051-P"]
            self.assertIn("S035", citations(row))
        area, = self.select("area_bounds", MAIN)
        self.assertEqual((area["conditions"]["from"], area["conditions"]["to"]),
                         (station(51), station(85)))

    def test_ic_not_interchangeable_across_boundaries(self):
        areas = {(r["conditions"]["route_id"], r["conditions"]["from"], r["conditions"]["to"])
                 for r in self.select("ic_area") if r["value"] == "TOICA"
                 and r["conditions"]["route_id"] in (MAIN, BRANCH, TAKETOYO)}
        self.assertEqual(areas, {(MAIN, station(11), station(91)), (BRANCH, station(85), station(112)),
                                 (TAKETOYO, station(1), station(10))})
        self.assertEqual({(r["conditions"]["boundary"], r["conditions"]["other_area"]): r["value"]
                          for r in self.select("sf_cross_area")
                          if r["conditions"]["boundary"] in self.main},
                         {(station(11), "Suica"): False, (station(91), "ICOCA"): False})
        for on, expected in [("2025-03-14", False), ("2025-03-15", True)]:
            records = self.catalog.query(OP, on, "jr:RULE-TOICA")["records"]
            self.assertEqual(bool(self.select("ic_introduction", BRANCH, records)), expected)
        self.assertEqual(len([r for r in self.catalog.records.values() if r["kind"] == "fare"
                              and r["status"] == "provisional" and r["conditions"]["ticket"] == "ic"]), 8)

    def test_conflicting_endpoints_and_connection_ids(self):
        cases = [
            ("JRC-CA-SECTION-ID-01", {"from": station(74)}, "重複"),
            ("JRC-TIME-CA-076-DOWN-LAST-W", {"to": station(91)}, "重複"),
            ("JRC-CA-001-CONNECTING-ROUTE-01", {"to": BRANCH}, "不一致"),
        ]
        for key, fields, message in cases:
            row = self.catalog.records[key]
            candidate = dict(row, record_id="TEST-DUP", conditions={**row["conditions"], **fields})
            with self.assertRaisesRegex(ValueError, message):
                self.catalog.register(candidate)

    def test_calendar_direction_and_overnight(self):
        times = [r for r in self.rows if r["kind"] == "timetable"
                 and r["conditions"]["route_id"] in (MAIN, BRANCH)]
        slots = {}
        for row in times:
            c = row["conditions"]
            key = (c["route_id"], row["subject_id"], c["direction"], c["calendar"], c["role"])
            self.assertNotIn(key, slots)
            slots[key] = (c["day_offset"], row["value"], c["to"])
        self.assertEqual(len(slots), 60)
        for cal in ("weekday", "weekend_holiday"):
            for line, s, dr, _, _ in slots:
                prefix = line, s, dr, cal
                self.assertLess(slots[prefix + ("first",)][:2], slots[prefix + ("last",)][:2])
            self.assertEqual(slots[MAIN, station(76), "down", cal, "last"], ("1", "00:01", station(85)))
            self.assertEqual(slots[BRANCH, station(85), "down", cal, "first"], ("0", "06:28", station(112)))
            self.assertEqual(slots[MAIN, station(43), "up", cal, "first"][2],
                             station(22 if cal == "weekday" else 26))
        for on, count in [("2026-03-13", 0), ("2026-03-14", 4), ("2026-03-15", 4)]:
            rows = self.catalog.query(OP, on, station(76), kind="timetable", calendar="weekend_holiday")
            self.assertEqual(sum(r["conditions"]["route_id"] == MAIN
                                 for r in rows["records"]), count)

    def test_scheduled_connections_are_not_minimum_transfer_times(self):
        for row in self.select("scheduled_interval_minutes"):
            c = row["conditions"]
            def minute(time):
                h, m = map(int, time.split(":"))
                return h * 60 + m
            self.assertEqual(minute(c["departure"]) - minute(c["arrival"]), row["value"])
            self.assertEqual(row["valid_from"], row["valid_to"])
        self.assertEqual(len(self.select("scheduled_interval_minutes")), 3)
