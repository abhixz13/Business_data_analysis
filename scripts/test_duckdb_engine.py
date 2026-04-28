#!/usr/bin/env python3
"""
Exercise duckdb_engine: SQL build, execute, YoY, derived metrics.

Run from repo root:
  PYTHONPATH=src python scripts/test_duckdb_engine.py

If ``cache/intersight_bookings_*.duckdb`` is missing, creates a minimal DuckDB
with sample rows so the pipeline can be validated offline.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "src") not in sys.path:
    sys.path.insert(0, str(ROOT / "src"))

import duckdb  # noqa: E402

from qbr_analyzer.duckdb_engine import (  # noqa: E402
    build_sql,
    calculate_derived_metrics,
    calculate_yoy,
    execute_query,
)
from qbr_analyzer.knowledge_loader import KnowledgeConfig, load_dataset  # noqa: E402
from qbr_analyzer.query_parser import parse_query  # noqa: E402
from qbr_analyzer.session_memory import SessionMemory  # noqa: E402


def _fail(msg: str) -> None:
    raise AssertionError(msg)


def _ensure_sample_duckdb(config: KnowledgeConfig) -> KnowledgeConfig:
    path = Path(config.duckdb_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    need_seed = True
    if path.is_file():
        conn = duckdb.connect(str(path), read_only=True)
        try:
            row = conn.execute(
                "SELECT COUNT(*) FROM information_schema.tables WHERE table_name = 'bookings'"
            ).fetchone()
            if row and row[0]:
                n = conn.execute("SELECT COUNT(*) FROM bookings").fetchone()[0]
                need_seed = n == 0
        except duckdb.Error:
            need_seed = True
        finally:
            conn.close()
    if not need_seed:
        return config
    conn = duckdb.connect(str(path))
    try:
        conn.execute("DROP TABLE IF EXISTS bookings")
        conn.execute(
            """
            CREATE TABLE bookings AS
            SELECT * FROM (
                SELECT 'EMEA' AS LEVEL_1_NAME, 20253 AS FISCAL_QUARTER_ID,
                       'Q3 ''25' AS SHORT_QUARTER_NAME, 100.0 AS ACTUAL_BOOKINGS,
                       'pApp' AS IntersightConsumption, 1 AS ORDER_LINE_NUMBER,
                       'Acme' AS CUSTOMER_NAME
                UNION ALL
                SELECT 'EMEA', 20263, 'Q3 ''26', 130.0, 'pApp', 2, 'Beta'
                UNION ALL
                SELECT 'Americas', 20253, 'Q3 ''25', 200.0, 'pApp', 3, 'Gamma'
                UNION ALL
                SELECT 'Americas', 20263, 'Q3 ''26', 150.0, 'pApp', 4, 'Delta'
            ) t
            """
        )
    finally:
        conn.close()
    return config


def main() -> None:
    config = load_dataset(
        "intersight_bookings_2026-04-24",
        project_root=ROOT,
        validate=False,
    )
    config = _ensure_sample_duckdb(config)

    session = SessionMemory(dataset_name=config.dataset_name)
    q = "pApp bookings by geography for Q3 FY26 with YoY"
    intent = parse_query(q, config, session)

    sql = build_sql(intent, config)
    print("--- SQL ---")
    print(sql)
    print("-----------")

    required_tokens = [
        '"LEVEL_1_NAME"',
        '"FISCAL_QUARTER_ID"',
        '"SHORT_QUARTER_NAME"',
        'SUM("ACTUAL_BOOKINGS")',
        '"IntersightConsumption"',
        "'pApp'",
        "IN (20253, 20263)",
        "GROUP BY",
    ]
    low = sql.lower()
    for tok in required_tokens:
        if tok.lower() not in low and tok not in sql:
            _fail(f"SQL missing expected fragment {tok!r}")

    df = execute_query(intent, config, read_only=True)
    if df.empty:
        _fail("execute_query returned empty DataFrame")

    for col in ("LEVEL_1_NAME", "FISCAL_QUARTER_ID", "bookings"):
        if col not in df.columns:
            _fail(f"raw query result missing column {col!r}")

    yoy_df = calculate_yoy(df, config)
    for col in (
        "LEVEL_1_NAME",
        "bookings_Q3_25",
        "bookings_Q3_26",
        "bookings_current",
        "bookings_prior",
        "bookings_yoy_delta",
        "bookings_yoy_growth_pct",
    ):
        if col not in yoy_df.columns:
            _fail(f"YoY frame missing column {col!r}")

    derived = calculate_derived_metrics(yoy_df, config)
    for col in ("yoy_delta", "yoy_growth_pct", "concentration_pct"):
        if col not in derived.columns:
            _fail(f"derived metrics missing column {col!r}")

    emea = derived.loc[derived["LEVEL_1_NAME"] == "EMEA"].iloc[0]
    if float(emea["bookings_yoy_delta"]) != 30.0:
        _fail(f"EMEA YoY delta expected 30, got {emea['bookings_yoy_delta']}")

    print("OK: duckdb_engine build, execute, YoY, and derived metrics validated.")


if __name__ == "__main__":
    main()
