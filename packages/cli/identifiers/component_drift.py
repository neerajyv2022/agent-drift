"""I-03: Component drift identifier.

Compares service lists between two NormalizedFixtures from different dates.
Detects services added or removed.

Algorithm: build sets of service IDs from both fixtures. Set difference gives
added (in b, not a) and removed (in a, not b).
"""

from __future__ import annotations


def check(fixture_a: dict, fixture_b: dict) -> dict:
    """Compare service lists between two NormalizedFixture dicts.

    Both fixtures must share the same source identifier if set on both.
    """
    source_a = fixture_a.get("source", "")
    source_b = fixture_b.get("source", "")
    if source_a and source_b and source_a != source_b:
        raise ValueError(f"source mismatch: {source_a!r} vs {source_b!r}")
    source = source_a or source_b

    services_a = fixture_a.get("services") or []
    services_b = fixture_b.get("services") or []

    ids_a = {s["id"]: s for s in services_a if s.get("id")}
    ids_b = {s["id"]: s for s in services_b if s.get("id")}

    added = [
        {"id": sid, "name": s.get("name")}
        for sid, s in sorted(ids_b.items())
        if sid not in ids_a
    ]
    removed = [
        {"id": sid, "name": s.get("name")}
        for sid, s in sorted(ids_a.items())
        if sid not in ids_b
    ]

    return {
        "identifier": "I-03-component-drift",
        "source": source,
        "drifted": bool(added or removed),
        "added": added,
        "removed": removed,
    }
