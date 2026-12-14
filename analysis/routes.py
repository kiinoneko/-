"""Trace a specified sequence of passenger lines. No fare or timetable inference."""

from collections import defaultdict
from itertools import pairwise

from .catalog import citations


def trace(catalog, operator, on, origin, destination, via, junctions=None):
    """Use only verified positions and explicit, reciprocal station connections."""
    if not via or len(set(via)) != len(via) or origin == destination:
        raise ValueError("経由する路線を重複なく指定し、異なる発着駅を指定してください")
    requested = None if junctions is None else list(junctions)
    if requested is not None and len(requested) != len(via) - 1:
        raise ValueError("接続駅は路線間ごとに1駅ずつ、乗車順に指定してください")
    result = {"schema_version": 1, "operator_id": operator, "on": on,
              "from": origin, "to": destination, "via": list(via),
              "status": "no_data", "stations": [], "junctions": [], "sources": []}
    positions = defaultdict(dict)
    links = {}
    names = {}
    for row in catalog.query(operator, on, kind="station")["records"]:
        line = row["conditions"].get("route_id")
        stop = row["subject_id"]
        if row["attribute"] == "name" and not row["conditions"]:
            names[stop] = row
        elif row["attribute"] == "sequence" and line in via:
            positions[line][stop] = row
        elif row["attribute"] == "connecting_route" and line in via:
            links[line, stop, row["value"]] = row

    junctions = []
    evidence = []
    for j, (a, b) in enumerate(pairwise(via)):
        shared = [s for s in positions[a].keys() & positions[b].keys()
                  if (a, s, b) in links and (b, s, a) in links]
        if requested is not None:
            if requested[j] not in shared:
                return result
            shared = [requested[j]]
        if len(shared) != 1:
            if shared:
                result["status"] = "ambiguous"
            return result
        stop = shared[0]
        junctions.append(stop)
        evidence.extend([links[a, stop, b], links[b, stop, a]])

    path = []
    ends = [origin, *junctions, destination]
    for line, (a, b) in zip(via, pairwise(ends)):
        index = positions[line]
        if a == b or a not in index or b not in index:
            return result
        first, last = index[a]["value"], index[b]["value"]
        order = {r["value"]: s for s, r in index.items()}
        step = 1 if first < last else -1
        for n in range(first, last + step, step):
            stop = order.get(n)
            if stop not in names:
                return result
            evidence.extend([names[stop], index[stop]])
            if path and n == first:
                path[-1]["record_ids"].append(index[stop]["record_id"])
                continue
            path.append({"station_id": stop, "name": names[stop]["value"],
                         "record_ids": [names[stop]["record_id"], index[stop]["record_id"]]})

    ids = sorted({sid for r in evidence for sid in citations(r)})
    repeated = sorted(s for s in {x["station_id"] for x in path}
                      if sum(x["station_id"] == s for x in path) > 1)
    result.update(repeated_stations=repeated, fare_review_required=bool(repeated),
                  status="matched", stations=path, junctions=junctions,
                  connection_ids=[r["record_id"] for r in evidence
                                  if r["attribute"] == "connecting_route"],
                  sources=[catalog.sources[sid] for sid in ids])
    return result
