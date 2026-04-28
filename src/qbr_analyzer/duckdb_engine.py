"""Build SQL from QueryIntent, run DuckDB, compute YoY and derived metrics."""

from __future__ import annotations

import math
import re
from typing import Any, Dict, List, Mapping, Optional, Tuple

import duckdb
import pandas as pd

from qbr_analyzer.knowledge_loader import KnowledgeConfig, MetricSpec
from qbr_analyzer.query_parser import QueryIntent


def _quote_ident(name: str) -> str:
    escaped = name.replace('"', '""')
    return f'"{escaped}"'


def _sql_string_literal(value: str) -> str:
    return "'" + value.replace("'", "''") + "'"


def _metric_by_name(config: KnowledgeConfig, name: str) -> Optional[MetricSpec]:
    for m in config.metrics:
        if m.name == name:
            return m
    return None


def _agg_expr(metric: MetricSpec) -> str:
    col = _quote_ident(metric.column)
    agg = metric.aggregation
    if agg == "sum":
        return f"SUM({col})"
    if agg == "avg":
        return f"AVG({col})"
    if agg == "count":
        return f"COUNT({col})"
    if agg == "count_distinct":
        return f"COUNT(DISTINCT {col})"
    if agg == "min":
        return f"MIN({col})"
    if agg == "max":
        return f"MAX({col})"
    raise ValueError(f"Unsupported aggregation: {agg!r}")


def _intent_aggregation_override(intent_agg: str, metric: MetricSpec) -> MetricSpec:
    """Use intent's aggregation only when it is compatible with the metric column."""
    if intent_agg == metric.aggregation:
        return metric
    if intent_agg in ("sum", "avg", "count", "min", "max"):
        return MetricSpec(
            name=metric.name,
            column=metric.column,
            aggregation=intent_agg,
            format=metric.format,
            description=metric.description,
        )
    return metric


def _where_clause(filters: Mapping[str, Any], config: KnowledgeConfig) -> str:
    parts: List[str] = []
    for key, raw in filters.items():
        if key.endswith("_filter") and isinstance(raw, dict):
            for _preset, frag in raw.items():
                if isinstance(frag, str) and frag.strip():
                    parts.append(f"({frag.strip()})")
            continue
        if not isinstance(key, str):
            continue
        col = _quote_ident(key)
        if isinstance(raw, (list, tuple)):
            if not raw:
                continue
            if all(isinstance(x, (int, float)) and not isinstance(x, bool) for x in raw):
                inner = ", ".join(str(int(x)) if isinstance(x, float) and x.is_integer() else str(x) for x in raw)
                parts.append(f"{col} IN ({inner})")
            else:
                inner = ", ".join(_sql_string_literal(str(x)) for x in raw)
                parts.append(f"{col} IN ({inner})")
        elif isinstance(raw, str):
            parts.append(f"{col} = {_sql_string_literal(raw)}")
        elif isinstance(raw, bool):
            parts.append(f"{col} = {str(raw).upper()}")
        elif isinstance(raw, int):
            parts.append(f"{col} = {raw}")
        elif isinstance(raw, float):
            if math.isfinite(raw) and raw == int(raw):
                parts.append(f"{col} = {int(raw)}")
            else:
                parts.append(f"{col} = {raw}")
    return " AND ".join(parts)


def _time_group_columns(config: KnowledgeConfig, intent: QueryIntent) -> List[str]:
    """Columns to add to SELECT/GROUP BY when time filtering is present."""
    t = config.time_config
    primary = t.primary_column
    if primary not in intent.filters:
        return []
    cols = [primary]
    if t.display_column and t.display_column not in cols:
        cols.append(t.display_column)
    return cols


def build_sql(intent: QueryIntent, config: KnowledgeConfig) -> str:
    """
    Generate SQL: SELECT dimensions + time keys + AGG(metrics), WHERE, GROUP BY.
    YoY is expressed as multiple fiscal quarter IDs in the time filter (parser).
    """
    if not intent.metrics:
        raise ValueError("QueryIntent.metrics is empty; cannot build SQL.")

    table = _quote_ident(config.table_name)
    dim_cols = list(dict.fromkeys(intent.dimensions))  # preserve order, dedupe
    time_cols = _time_group_columns(config, intent)
    group_cols: List[str] = []
    for c in dim_cols + time_cols:
        if c not in group_cols:
            group_cols.append(c)

    select_parts: List[str] = []
    for c in group_cols:
        select_parts.append(_quote_ident(c))

    for mname in intent.metrics:
        spec = _metric_by_name(config, mname)
        if not spec:
            raise ValueError(f"Unknown metric {mname!r} in knowledge config.")
        eff = _intent_aggregation_override(intent.aggregation, spec)
        alias = _quote_ident(mname)
        select_parts.append(f"{_agg_expr(eff)} AS {alias}")

    select_sql = ",\n  ".join(select_parts)
    where_sql = _where_clause(intent.filters, config)
    group_sql = ", ".join(_quote_ident(c) for c in group_cols)

    sql = f"""SELECT
  {select_sql}
FROM {table}"""
    if where_sql:
        sql += f"\nWHERE {where_sql}"
    sql += f"\nGROUP BY {group_sql}"
    return sql


def execute_sql(
    sql: str,
    duckdb_path: str,
    *,
    read_only: bool = True,
) -> pd.DataFrame:
    """Run SQL and return a DataFrame."""
    conn = duckdb.connect(duckdb_path, read_only=read_only)
    try:
        return conn.execute(sql).df()
    finally:
        conn.close()


def execute_query(
    intent: QueryIntent,
    config: KnowledgeConfig,
    *,
    read_only: bool = True,
) -> pd.DataFrame:
    """Build SQL from *intent* and execute against *config.duckdb_path*."""
    sql = build_sql(intent, config)
    return execute_sql(sql, config.duckdb_path, read_only=read_only)


def get_table_row_count(
    config: KnowledgeConfig,
    *,
    read_only: bool = True,
) -> int:
    """Return ``COUNT(*)`` for the configured DuckDB table (``config.table_name``)."""
    table = _quote_ident(config.table_name)
    sql = f"SELECT COUNT(*) FROM {table}"
    conn = duckdb.connect(config.duckdb_path, read_only=read_only)
    try:
        row = conn.execute(sql).fetchone()
        if row is None or row[0] is None:
            return 0
        return int(row[0])
    finally:
        conn.close()


def _sanitize_suffix(label: Any) -> str:
    s = str(label)
    return re.sub(r"[^0-9a-zA-Z_]+", "_", s).strip("_") or "period"


def _yoy_metric_and_dim_columns(df: pd.DataFrame, config: KnowledgeConfig) -> Tuple[List[str], List[str]]:
    """Infer grouping dimensions and metric aliases from the result frame."""
    tc = config.time_config
    time_exclude = {tc.primary_column, tc.display_column, tc.full_label_column}
    metric_names = [m.name for m in config.metrics if m.name in df.columns]
    dim_cols = [
        c
        for c in df.columns
        if c not in time_exclude and c not in metric_names and c != tc.primary_column
    ]
    return dim_cols, metric_names


def calculate_yoy(df: pd.DataFrame, config: KnowledgeConfig) -> pd.DataFrame:
    """
    Pivot fiscal quarters to wide columns, then add current, prior, YoY delta and growth %.
    Expects at least two distinct fiscal period IDs in the frame (typical YoY SQL result).
    """
    primary = config.time_config.primary_column
    if primary not in df.columns:
        return df.copy()

    ids = sorted({int(x) for x in df[primary].dropna().unique()})
    if len(ids) < 2:
        return df.copy()

    prior_id, cur_id = ids[0], ids[-1]
    dim_cols, metric_names = _yoy_metric_and_dim_columns(df, config)
    if not metric_names:
        return df.copy()

    display = config.time_config.display_column
    id_to_label: Dict[int, str] = {}
    if display in df.columns:
        sub = df[[primary, display]].drop_duplicates()
        for _, row in sub.iterrows():
            try:
                id_to_label[int(row[primary])] = str(row[display])
            except (TypeError, ValueError):
                continue
    for fid in ids:
        id_to_label.setdefault(fid, str(fid))

    merged = df.groupby(dim_cols + [primary], dropna=False)[metric_names].sum().reset_index()
    index_cols = list(dim_cols)
    if not index_cols:
        merged = merged.copy()
        merged["__qbr_row__"] = 0
        index_cols = ["__qbr_row__"]

    wide: Optional[pd.DataFrame] = None
    for m in metric_names:
        pvt = merged.pivot_table(
            index=index_cols,
            columns=primary,
            values=m,
            aggfunc="sum",
        )

        def _col_rename(c: Any, metric_name: str = m) -> str:
            try:
                cid = int(c)
            except (TypeError, ValueError):
                return f"{metric_name}_{_sanitize_suffix(c)}"
            return f"{metric_name}_{_sanitize_suffix(id_to_label.get(cid, cid))}"

        pvt = pvt.rename(columns=_col_rename)
        pvt = pvt.reset_index()
        if wide is None:
            wide = pvt
        else:
            wide = wide.merge(pvt, on=index_cols, how="outer")

    assert wide is not None
    out = wide.drop(columns=["__qbr_row__"], errors="ignore")

    for m in metric_names:
        cur_col = f"{m}_{_sanitize_suffix(id_to_label.get(cur_id, cur_id))}"
        prior_col = f"{m}_{_sanitize_suffix(id_to_label.get(prior_id, prior_id))}"
        if cur_col not in out.columns or prior_col not in out.columns:
            prefixed = [c for c in out.columns if str(c).startswith(f"{m}_") and c not in dim_cols]
            if len(prefixed) >= 2:
                prefixed_sorted = sorted(prefixed)
                prior_col, cur_col = prefixed_sorted[0], prefixed_sorted[-1]
            else:
                continue
        cur_s = pd.to_numeric(out[cur_col], errors="coerce")
        prior_s = pd.to_numeric(out[prior_col], errors="coerce")
        out[f"{m}_current"] = cur_s
        out[f"{m}_prior"] = prior_s
        delta = cur_s - prior_s
        out[f"{m}_yoy_delta"] = delta
        growth = pd.Series(pd.NA, index=out.index, dtype="Float64")
        mask = prior_s.notna() & (prior_s.abs() > 0)
        growth.loc[mask] = (delta.loc[mask] / prior_s.loc[mask].abs()) * 100.0
        out[f"{m}_yoy_growth_pct"] = growth

    return out


def calculate_derived_metrics(df: pd.DataFrame, config: KnowledgeConfig) -> pd.DataFrame:
    """
    Apply ``derived_metrics`` from the knowledge file where formulas match supported patterns.
    - ``yoy_delta`` / ``yoy_growth_pct``: aliased from the first ``*_yoy_delta`` / ``*_yoy_growth_pct`` column.
    - ``concentration_pct``: share of primary metric ``*_current`` across rows (if present).
    """
    out = df.copy()
    derived = config.derived_metrics or {}
    if not isinstance(derived, dict):
        return out

    delta_cols = [c for c in out.columns if str(c).endswith("_yoy_delta")]
    pct_cols = [c for c in out.columns if str(c).endswith("_yoy_growth_pct")]

    if "yoy_delta" in derived and delta_cols and "yoy_delta" not in out.columns:
        out["yoy_delta"] = out[delta_cols[0]]

    if "yoy_growth_pct" in derived and pct_cols and "yoy_growth_pct" not in out.columns:
        out["yoy_growth_pct"] = out[pct_cols[0]]

    if "concentration_pct" in derived:
        primary = config.business_rules.get("primary_metric") if config.business_rules else None
        value_col: Optional[str] = None
        if isinstance(primary, str):
            cand = f"{_metric_column_to_name(config, primary)}_current"
            if cand in out.columns:
                value_col = cand
        if value_col is None:
            current_cols = [c for c in out.columns if str(c).endswith("_current")]
            if current_cols:
                value_col = current_cols[0]
        if value_col and value_col in out.columns:
            vals = pd.to_numeric(out[value_col], errors="coerce")
            total = vals.sum()
            if pd.notna(total) and total != 0:
                out["concentration_pct"] = (vals / total) * 100.0
            else:
                out["concentration_pct"] = pd.NA

    return out


def _metric_column_to_name(config: KnowledgeConfig, column: str) -> str:
    for m in config.metrics:
        if m.column == column:
            return m.name
    return _sanitize_suffix(column)
