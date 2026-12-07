"""Column metadata for the master hexagon table.

Every module that adds a column to the master table also registers its meaning,
unit, source and rule here. build_master.py fails if a column has no entry, and
the data dictionary report is written from this registry.
"""

from __future__ import annotations

COLUMNS: dict[str, dict[str, str]] = {}


def describe(col: str, meaning: str, unit: str, source: str, rule: str) -> None:
    COLUMNS[col] = {"meaning": meaning, "unit": unit, "source": source, "rule": rule}
