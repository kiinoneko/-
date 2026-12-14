"""Kansai Line observations and boundary tests for directive 004."""

from collections import Counter
from decimal import Decimal
from itertools import pairwise
from unittest import TestCase

from analysis.catalog import Catalog, citations
from analysis.fares import compare
from analysis.routes import trace

OP, DAY = "jr-central", "2026-12-14"
CE, CA, CJ = "jr:JRC-001", "jr:JRC-002", "jr:JRC-003"
WEST, KISEI, ISE = "jr:JRW-KANSAI", "jr:JRC-KISEI", "ise:ise"


def station(i):
    return f"jr:JRS-{i:06}"


class KansaiTest(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cat = Catalog()
        cls.rows = cls.cat.query(OP, DAY)["records"]
        cls.ids = list(map(station, [76, *range(92, 109)]))

    def select(self, attr, rows=None):
        return [r for r in (self.rows if rows is None else rows) if r["attribute"] == attr
                and (r["subject_id"] == CJ or r["conditions"].get("route_id") == CJ)]

    def test_prototype_and_station_coverage(self):
        names = "名古屋 八田 春田 蟹江 永和 弥富 長島 桑名 朝日 富田 富田浜 四日市 南四日市 河原田 河曲 加佐登 井田川 亀山"
        for attr in ("name", "sales_service"):
            rows = {r["subject_id"]: r["value"] for r in self.rows
                    if r["attribute"] == attr and r["subject_id"] in self.ids}
            self.assertEqual(set(rows), set(self.ids))
            if attr == "name":
                self.assertEqual([rows[s] for s in self.ids], names.split())
            else:
                self.assertEqual(sum("遠隔" in v for v in rows.values()), 11)
                self.assertEqual(sum("日中有人" in v for v in rows.values()), 2)
        for attr in ("sequence", "station_number"):
            actual = {r["subject_id"]: r["value"] for r in self.select(attr)}
            self.assertEqual(actual, {s: i + 1 if attr == "sequence" else f"CJ{i:02}"
                                      for i, s in enumerate(self.ids)})
        self.assertEqual({r["subject_id"] for r in self.select("connecting_route")}, set(self.ids))

    def test_route_and_ordered_sections(self):
        route = {r["attribute"]: r["value"] for r in self.rows
                 if r["subject_id"] == CJ and not r["conditions"]}
        self.assertEqual((route["name"], route["operator"], route["fare_class"]),
                         ("関西本線", OP, "trunk"))
        self.assertEqual((route["origin_id"], route["terminus_id"]), (self.ids[0], self.ids[-1]))
        self.assertEqual((route["length_km"], route["station_count"], route["reported_station_count"]),
                         (59.9, 18, 17))
        self.assertEqual((route["track_layout"], route["electrification"]), ("単線一部複線", "直流1500V"))
        sections = sorted(self.select("section_id"), key=lambda r: r["value"])
        self.assertEqual([s["value"] for s in sections], [f"{CJ}-S{i:02}" for i in range(1, 5)])
        self.assertEqual([(s["conditions"]["from"], s["conditions"]["to"]) for s in sections],
                         list(pairwise(map(station, (76, 98, 102, 104, 108)))))

    def test_secondary_distances_are_audit_only(self):
        self.assertEqual(self.cat.sources["S003"]["type"], "secondary")
        self.assertFalse(any({"S003", "S119", "S120", "S121"} & set(citations(r)) for r in self.rows))
        self.assertEqual(len(self.select("line_origin_km")), 2)
        self.assertFalse(self.select("previous_segment_km"))

        def distances(attr):
            return {r["subject_id"]: Decimal(str(r["value"]))
                    for r in self.select(attr, self.cat.records.values())}

        km, previous = distances("line_origin_km"), distances("previous_segment_km")
        self.assertEqual(set(km), set(self.ids))
        self.assertEqual(set(previous), set(self.ids[1:]))
        for a, b in pairwise(self.ids):
            self.assertGreater(previous[b], 0)
            self.assertEqual(km[b] - km[a], previous[b])
        self.assertEqual(sum(previous.values()), Decimal("59.9"))
        parts = self.select("section_length_km", self.cat.records.values())
        self.assertEqual({r["conditions"]["section_id"] for r in parts},
                         {r["value"] for r in self.select("section_id")})
        for r in parts:
            c = r["conditions"]
            self.assertEqual(km[c["to"]] - km[c["from"]], Decimal(str(r["value"])))

    def test_seven_trips_and_twelve_splits(self):
        cases = [
            (76, 98, 8, 360, [(96, 550, 0)]),
            (76, 102, 12, 490, [(98, 610, 0)]),
            (76, 108, 18, 990, [(98, 1040, 0), (102, 910, 80)]),
            (10, 98, 25, 1180, [(1, 1120, 60), (76, 1140, 40)]),
            (10, 102, 29, 1350, [(1, 1330, 20), (76, 1270, 80)]),
            (10, 108, 35, 1980, [(1, 1680, 300), (76, 1770, 210)]),
            (9, 108, 34, 1690, [(1, 1680, 10), (76, 1680, 10)]),
        ]
        used = set()
        for a, b, count, amount, cases_at_stops in cases:
            with self.subTest(origin=a, destination=b):
                args = self.cat, OP, DAY, station(a), station(b)
                via = [CJ] if a == 76 else [CE, CA, CJ]
                path = trace(*args, via)
                self.assertEqual(path["junctions"], [] if a == 76 else [station(1), station(76)])
                ids = [s["station_id"] for s in path["stations"]]
                self.assertEqual((len(ids), len(set(ids))), (count, count))
                self.assertEqual((ids[0], ids[-1]), args[3:])
                splits = [station(i) for i, _, _ in cases_at_stops]
                out = compare(*args, splits)
                self.assertEqual(out["through"]["amount_yen"], amount)
                self.assertEqual(out["records"][0]["conditions"]["via"], ">".join(via))
                self.assertEqual([(o["amount_yen"], o["difference_yen"], o["savings_yen"])
                                  for o in out["splits"]],
                                 [(p, p - amount, saved) for _, p, saved in cases_at_stops])
                for row in out["records"]:
                    self.assertEqual((row["source_id"], row["status"]), ("S090", "verified"))
                    used.add(row["record_id"])
                    c = row["conditions"]
                    leg = trace(self.cat, OP, DAY, c["from"], c["to"], c["via"].split(">"))
                    self.assertEqual([s["station_id"] for s in leg["stations"]],
                                     ids[ids.index(c["from"]):ids.index(c["to"]) + 1])
        self.assertEqual(len(used), 19)

    def test_unpriced_legs_and_unobserved_days(self):
        for day, ticket in [(DAY, "ic"), ("2026-12-13", "paper"), ("2026-12-15", "paper")]:
            out = compare(self.cat, OP, day, station(10), station(108), [station(1)], ticket)
            self.assertEqual(out["through"]["status"], "no_data")
            self.assertNotIn("savings_yen", out["splits"][0])
        out = compare(self.cat, OP, DAY, station(76), station(108), [station(104)])
        self.assertEqual(out["splits"][0]["status"], "no_data")
        self.assertNotIn("savings_yen", out["splits"][0])
        self.assertIsNone(compare(self.cat, OP, DAY, station(108), station(98))["through"]["amount_yen"])

    def test_junctions_and_external_routes(self):
        links = {(r["subject_id"], r["value"]) for r in self.select("connecting_route")}
        for i, target in [(76, CA), (96, "meitetsu:bisai"), (98, "yoro:main"),
                          (104, ISE), (108, KISEI), (108, WEST)]:
            self.assertIn((station(i), target), links)
        self.assertEqual({r["subject_id"]: r["value"] for r in self.select("boundary_operator")},
                         {station(104): "ise", station(108): "jr-west"})
        for target, via in [("jr:JRW-KAMO", [CJ, WEST]), ("ise:tsu", [CJ, ISE]),
                            (station(10), [CJ, CE])]:
            self.assertEqual(trace(self.cat, OP, DAY, station(76), target, via)["status"], "no_data")
        reverse = trace(self.cat, OP, DAY, station(108), station(10), [CJ, CA, CE])
        self.assertEqual(reverse["junctions"], [station(76), station(1)])

    def test_special_and_barrier_free_prices(self):
        bases = {(r["conditions"]["from"], r["conditions"]["to"]): r["value"] for r in self.rows
                 if r["subject_id"] == "jr:RULE-SPECIAL" and r["attribute"] == "base_yen"
                 and r["conditions"]["to"] in self.ids[1:]}
        self.assertEqual(Counter(bases.values()), {350: 1, 480: 10})
        for end, total in [(98, 360), (102, 490)]:
            self.assertEqual(bases[station(76), station(end)] + 10, total)
            self.assertEqual(compare(self.cat, OP, DAY, station(76), station(end))
                             ["through"]["amount_yen"], total)
        area, = self.select("area_bounds")
        self.assertEqual((area["conditions"]["from"], area["conditions"]["to"]),
                         (station(76), station(102)))
        obu = compare(self.cat, OP, DAY, station(1), station(102))
        self.assertIn("S035", citations(obu["records"][0]))
        self.assertEqual(obu["through"]["amount_yen"], 990)

    def test_ic_boundaries(self):
        area, = self.select("ic_area")
        self.assertEqual((area["value"], area["conditions"]["from"], area["conditions"]["to"]),
                         ("TOICA", station(76), station(108)))
        self.assertEqual(self.select("adjacent_ic_area")[0]["value"], "ICOCA")
        cross = self.cat.records["JRC-RULE-TOICA-CROSS-108"]
        self.assertIs(cross["value"], False)
        self.assertEqual(cross["conditions"]["boundary"], station(108))
        ise = self.cat.records["JRC-RULE-TOICA-ISE"]
        self.assertEqual(ise["conditions"]["route_id"], ISE)
        self.assertIs(ise["value"], False)
        self.assertFalse(any(r["conditions"].get("route_id") == ISE and r["attribute"] == "ic_area"
                             for r in self.rows))

    def test_winter_pass_and_ise_supplement(self):
        for day, inside in [("2026-12-10", False), ("2026-12-11", True),
                            ("2027-01-11", True), ("2027-01-12", False)]:
            rows = self.cat.query(OP, day, "jr:RULE-18-WINTER")["records"]
            self.assertEqual(bool(self.select("eligible_trains", rows)), inside)
            self.assertEqual([r["value"] for r in rows if r["attribute"] == "pass_valid"
                              and r["conditions"]["route_id"] == ISE], [False] if inside else [])
        self.assertEqual(self.cat.records["JRC-RULE-ISE-ADULT"]["value"], 520)
        self.assertEqual(self.cat.records["JRC-RULE-ISE-EXPRESS"]["value"], 320)
        self.assertEqual(compare(self.cat, OP, DAY, station(104), "ise:tsu")["through"]["status"],
                         "no_data")

    def test_timetable_and_rollover(self):
        records = {r["conditions"]["service_id"] + "-" + r["conditions"]["calendar"]: r
                   for r in self.select("departure")}
        self.assertEqual(len(records), 32)
        for calendar in ("weekday", "weekend_holiday"):
            for i, direction, first, last, end in [
                (76, "DOWN", "05:40", "23:57", 102), (98, "UP", "05:35", "23:26", 76),
                (98, "DOWN", "05:42", "00:24", 102), (102, "UP", "05:20", "23:10", 76),
                (102, "DOWN", "05:59", "00:25", 108), (104, "UP", "05:11", "22:36", 76),
                (104, "DOWN", "06:07", "00:32", 108), (108, "UP", "04:54", "22:19", 76),
            ]:
                key = f"jr:CJ-{i:03}-{direction}-"
                self.assertEqual(records[key + "FIRST-" + calendar]["value"], first)
                row = records[key + "LAST-" + calendar]
                self.assertEqual((row["value"], row["conditions"]["to"]), (last, station(end)))
                self.assertEqual(row["conditions"]["day_offset"], "1" if last.startswith("00:") else "0")
        for day, count in [("2026-03-13", 0), ("2026-03-14", 32)]:
            self.assertEqual(len(self.select("departure", self.cat.query(OP, day)["records"])), count)

    def test_holiday_seating_exception(self):
        for day, expected in [("2026-12-24", False), ("2026-12-25", True),
                              ("2027-01-05", True), ("2027-01-06", False)]:
            rows = self.cat.query(OP, day, "jr:RULE-NANKI")["records"]
            self.assertEqual(bool(self.select("seat_restriction", rows)), expected)

    def test_scheduled_intervals(self):
        rows = [r for r in self.rows if r["attribute"] == "scheduled_interval_minutes"
                and r["conditions"].get("next_route") in (CA, CJ, WEST)]
        self.assertEqual({r["subject_id"]: r["value"] for r in rows},
                         {station(1): 4, station(76): 7, station(108): 7})
        for row in rows:
            def minutes(clock):
                h, m = map(int, clock.split(":"))
                return 60 * h + m
            c = row["conditions"]
            self.assertEqual(minutes(c["departure"]) - minutes(c["arrival"]), row["value"])
            self.assertEqual((row["valid_from"], row["valid_to"]), (DAY, DAY))
