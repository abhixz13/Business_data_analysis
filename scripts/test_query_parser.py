#!/usr/bin/env python3
"""
Integration checks for query_parser + session_memory.

Run from repo root:
  PYTHONPATH=src python scripts/test_query_parser.py
"""

from __future__ import annotations

import sys
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "src") not in sys.path:
    sys.path.insert(0, str(ROOT / "src"))

from qbr_analyzer.knowledge_loader import load_dataset  # noqa: E402
from qbr_analyzer.query_parser import (  # noqa: E402
    detect_chart_request,
    map_term_to_column,
    parse_query,
)
from qbr_analyzer.session_memory import SessionMemory, load_session  # noqa: E402


def _fail(msg: str) -> None:
    raise AssertionError(msg)


def main() -> None:
    config = load_dataset(
        "intersight_bookings_2026-04-24",
        project_root=ROOT,
        validate=False,
    )
    session = SessionMemory(dataset_name=config.dataset_name)

    q = "Show me pApp bookings by geography for Q3 FY26"
    intent = parse_query(q, config, session)

    if intent.raw_query != q:
        _fail("raw_query should preserve the original string")
    if intent.metrics != ["bookings"]:
        _fail(f"expected metrics ['bookings'], got {intent.metrics}")
    if intent.dimensions != ["LEVEL_1_NAME"]:
        _fail(f"expected geography → LEVEL_1_NAME, got {intent.dimensions}")
    if intent.filters.get("IntersightConsumption") != "pApp":
        _fail(f"expected pApp product filter, got {intent.filters}")
    fq = config.time_config.primary_column
    if intent.filters.get(fq) != 20263:
        _fail(f"expected Q3 FY26 quarter id on {fq}, got {intent.filters!r}")
    if intent.time_period != "Q3 FY26":
        _fail(f"expected time_period 'Q3 FY26', got {intent.time_period!r}")
    if intent.time_comparison is not None:
        _fail("no YoY/QoQ phrase → time_comparison should be None")
    if intent.aggregation != "sum":
        _fail(f"expected default sum aggregation, got {intent.aggregation!r}")
    if intent.chart_requested:
        _fail("chart_requested should be False for this query")
    if intent.chart_type is not None:
        _fail("chart_type should be None")

    has, ctype = detect_chart_request("Plot a line chart of bookings by segment")
    if not has or ctype != "line":
        _fail(f"chart detection failed: {has=!r}, {ctype=!r}")

    path = session.save_session(project_root=ROOT)
    if not path.is_file():
        _fail(f"save_session did not create {path}")

    loaded = load_session(config.dataset_name, project_root=ROOT)
    if loaded.learned_mappings != session.learned_mappings:
        _fail("round-trip learned_mappings mismatch")

    # Unmapped term: user picks first clarification option (geography / LEVEL_1_NAME)
    s2 = SessionMemory(dataset_name=config.dataset_name)
    with patch("builtins.input", side_effect=["1"]):
        col = map_term_to_column("division", config, s2)
    if col != "LEVEL_1_NAME":
        _fail(f"expected LEVEL_1_NAME from clarification, got {col!r}")
    if s2.get_mapping("division") != "LEVEL_1_NAME":
        _fail("session should learn 'division' → LEVEL_1_NAME")

    intent2 = parse_query(
        "Show pApp bookings by division for Q3 FY26", config, s2
    )
    if intent2.dimensions != ["LEVEL_1_NAME"]:
        _fail(
            f"learned 'division' should resolve to LEVEL_1_NAME, got {intent2.dimensions}"
        )

    print("OK: query_parser + session_memory checks passed.")


if __name__ == "__main__":
    main()
