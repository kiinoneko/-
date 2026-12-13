"""Compare observed, tax/charge-inclusive adult prices. No fare inference."""

from collections import defaultdict

from .catalog import citations


def compare(catalog, operator, on, origin, destination, splits=(), ticket="paper"):
    """Each split is a separate two-ticket option, in the specified direction."""
    if len(set((origin, destination, *splits))) != 2 + len(splits):
        raise ValueError("発駅・着駅・各分割候補に異なるIDを指定してください")
    rows = catalog.query(operator, on, kind="fare")["records"]
    by_pair = defaultdict(list)
    for row in rows:
        c = row["conditions"]
        if c["passenger"] == "adult" and c["ticket"] == ticket:
            if set(c) == {"from", "to", "via", "passenger", "ticket"}:
                by_pair[c["from"], c["to"]].append(row)

    used = {}

    def price(stations):
        legs = []
        for start, end in zip(stations, stations[1:]):
            matches = by_pair[start, end]
            if len(matches) != 1:
                return {"stations": stations, "status": "ambiguous" if matches else "no_data",
                        "unresolved": [start, end], "amount_yen": None}
            legs.append(matches[0])
        used.update((r["record_id"], r) for r in legs)
        return {"stations": stations, "status": "matched",
                "amount_yen": sum(r["value"] for r in legs),
                "record_ids": [r["record_id"] for r in legs]}

    through = price([origin, destination])
    options = []
    for stop in splits:
        option = price([origin, stop, destination])
        if through["status"] == option["status"] == "matched":
            option["difference_yen"] = option["amount_yen"] - through["amount_yen"]
            option["savings_yen"] = max(0, -option["difference_yen"])
        options.append(option)
    refs = sorted({sid for row in used.values() for sid in citations(row)})
    return {"schema_version": 1, "operator_id": operator, "on": on,
            "ticket": ticket, "passenger": "adult", "through": through, "splits": options,
            "records": list(used.values()), "sources": [catalog.sources[sid] for sid in refs]}
