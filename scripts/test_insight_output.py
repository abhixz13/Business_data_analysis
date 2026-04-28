#!/usr/bin/env python3
"""
Validate insight_generator + output_formatter on a sample YoY-style DataFrame.

Run from repo root:
  PYTHONPATH=src python scripts/test_insight_output.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "src") not in sys.path:
    sys.path.insert(0, str(ROOT / "src"))

from qbr_analyzer.insight_generator import generate_insights  # noqa: E402
from qbr_analyzer.knowledge_loader import load_dataset  # noqa: E402
from qbr_analyzer.output_formatter import (  # noqa: E402
    format_table,
    generate_chart,
    select_chart_type,
)
from qbr_analyzer.query_parser import QueryIntent  # noqa: E402


def _fail(msg: str) -> None:
    raise AssertionError(msg)


def main() -> None:
    config = load_dataset(
        "intersight_bookings_2026-04-24",
        project_root=ROOT,
        validate=False,
    )

    df = pd.DataFrame(
        {
            "LEVEL_1_NAME": ["EMEA", "Americas", "APJ"],
            "bookings_current": [2_345_678, 1_200_000, 800_000],
            "bookings_prior": [1_800_000, 900_000, 950_000],
            "bookings_yoy_growth_pct": [30.3, 33.3, -15.8],
        }
    )

    intent = QueryIntent(
        dimensions=["LEVEL_1_NAME"],
        metrics=["bookings"],
        chart_requested=True,
        chart_type="bar",
        raw_query="test",
    )

    insights = generate_insights(df, config, intent)
    if not (1 <= len(insights) <= 4):
        _fail(f"expected 1–4 insights, got {len(insights)}: {insights}")
    joined = " ".join(insights)
    if "🌍" not in joined:
        _fail("expected top-performer icon in insights")
    if "📈" not in joined:
        _fail("expected growth icon in insights")
    if "📉" not in joined:
        _fail("expected decline icon in insights")
    if "⚠️" not in joined:
        _fail("expected significant-change icon (threshold 20%)")
    if "$2,345,678" not in joined and "2,345,678" not in joined:
        _fail("expected formatted currency in insights")
    if "+33.3%" not in joined and "33.3%" not in joined:
        _fail("expected YoY percent in insights")

    html = format_table(df, config)
    if not isinstance(html, str) or len(html) < 100:
        _fail("format_table should return a substantial HTML string")
    if "datatable" not in html.lower() and "table" not in html.lower():
        _fail("HTML table output should reference a table/datatable")

    ctype = select_chart_type(df, intent, config)
    if ctype != "bar":
        _fail(f"expected bar chart for 1 dim / 1 metric, got {ctype!r}")

    fig = generate_chart(df, intent, config)
    if fig is None:
        _fail("generate_chart should return a figure for sample data")
    layout = getattr(fig, "layout", None)
    if layout is None:
        _fail("figure should have a layout")

    print("OK — insights:", len(insights))
    for i, line in enumerate(insights, 1):
        print(f"  {i}. {line}")
    print("OK — HTML length:", len(html))
    print("OK — chart:", type(fig).__name__)

    df_no_yoy = pd.DataFrame(
        {"LEVEL_1_NAME": ["A", "B"], "bookings_current": [100, 200]}
    )
    ins2 = generate_insights(df_no_yoy, config, intent)
    if not ins2 or not any("🌍" in s for s in ins2):
        _fail("without YoY columns, should still emit top-performer insight")
    if any("📈" in s or "📉" in s for s in ins2):
        _fail("without YoY columns, should not emit growth/decline bullets")
    print("OK — missing YoY handling:", len(ins2), "insight(s)")


if __name__ == "__main__":
    main()
