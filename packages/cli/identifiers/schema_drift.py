"""I-01: Schema drift identifier.

Compares JSON response structure between two captures of the same source.
Detects keys renamed, fields nested differently, new fields added, or removed.

Algorithm: recursively extract the set of JSON key paths from both files.
For arrays, compare the structure of the first element only (schema shape,
not every element). Report added, removed, and type-changed paths.
"""

from __future__ import annotations

import json
from pathlib import Path

_JSON_TYPE = {
    "str": "string",
    "int": "integer",
    "float": "number",
    "bool": "boolean",
    "NoneType": "null",
    "list": "array",
    "dict": "object",
}


def _schema_paths(obj, prefix: str = "$") -> dict[str, str]:
    """Return {path: json_type} for all leaf paths. Arrays use first element only."""
    if isinstance(obj, dict):
        paths: dict[str, str] = {}
        for key, value in sorted(obj.items()):
            paths.update(_schema_paths(value, f"{prefix}.{key}"))
        return paths
    if isinstance(obj, list):
        if not obj:
            return {prefix: "array"}
        return _schema_paths(obj[0], f"{prefix}[]")
    return {prefix: _JSON_TYPE.get(type(obj).__name__, type(obj).__name__)}


def check(path_a: str | Path, path_b: str | Path, source: str) -> dict:
    """Compare schema structure of two component fixture files.

    Returns the standard identifier result dict with identifier, source,
    drifted, and a list of changes (added / removed / changed).
    """
    with open(path_a, encoding="utf-8") as f:
        raw_a = json.load(f)
    with open(path_b, encoding="utf-8") as f:
        raw_b = json.load(f)

    schema_a = _schema_paths(raw_a)
    schema_b = _schema_paths(raw_b)

    keys_a = set(schema_a)
    keys_b = set(schema_b)

    changes: list[dict] = []
    for path in sorted(keys_b - keys_a):
        changes.append({"path": path, "type": "added"})
    for path in sorted(keys_a - keys_b):
        changes.append({"path": path, "type": "removed"})
    for path in sorted(keys_a & keys_b):
        if schema_a[path] != schema_b[path]:
            changes.append({
                "path": path,
                "type": "changed",
                "before": schema_a[path],
                "after": schema_b[path],
            })

    return {
        "identifier": "I-01-schema-drift",
        "source": source,
        "drifted": bool(changes),
        "changes": changes,
    }
