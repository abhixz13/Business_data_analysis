"""Auto-generate 3–4 bullet insights from analysis results (YoY-aware)."""

from __future__ import annotations

import re
from typing import Any, List, Optional, Tuple

import pandas as pd

from qbr_analyzer.knowledge_loader import KnowledgeConfig, MetricSpec
from qbr_analyzer.query_parser import QueryIntent

_ICON_TOP = "🌍"
_ICON_GROW = "📈"
_ICON_DECLINE = "📉"
_ICON_SIG = "⚠️"

_MAX_INSIGHTS = 4


def _significance_threshold(config: KnowledgeConfig) -> float:
    br = config.business_rules or {}
    raw = br.get("significance_threshold", 20)
    try:
        return float(raw)
    except (TypeError, ValueError):
        return 20.0


def _metric_by_name(config: KnowledgeConfig, name: str) -> Optional[MetricSpec]:
    for m in config.metrics:
        if m.name == name:
            return m
    return None


def _primary_metric_name(config: KnowledgeConfig) -> Optional[str]:
    br = config.business_rules or {}
    pm = br.get("primary_metric")
    if not isinstance(pm, str):
        return None
    for m in config.metrics:
        if m.column == pm or m.name == pm:
            return m.name
    return None


def _base_metric_from_column(col: str) -> Optional[str]:
    for suf in ("_yoy_growth_pct", "_yoy_delta", "_current", "_prior"):
        if str(col).endswith(suf):
            return str(col)[: -len(suf)]
    return None


def _infer_value_and_growth_columns(
    df: pd.DataFrame, config: KnowledgeConfig
) -> Tuple[Optional[str], Optional[str]]:
    """Pick a headline *current* value column and matching YoY % column."""
    primary = _primary_metric_name(config)
    if primary:
        cur = f"{primary}_current"
        gcol = f"{primary}_yoy_growth_pct"
        if cur in df.columns:
            return cur, gcol if gcol in df.columns else None

    current_cols = [c for c in df.columns if str(c).endswith("_current")]
    if not current_cols:
        numeric = [
            c
            for c in df.columns
            if pd.api.types.is_numeric_dtype(df[c])
            and not str(c).endswith("_yoy_growth_pct")
        ]
        if numeric:
            return str(numeric[0]), None
        return None, None

    cur = str(current_cols[0])
    base = _base_metric_from_column(cur)
    gcol = f"{base}_yoy_growth_pct" if base else None
    if gcol and gcol in df.columns:
        return cur, gcol
    growth_cols = [c for c in df.columns if str(c).endswith("_yoy_growth_pct")]
    return cur, str(growth_cols[0]) if growth_cols else None


def _label_columns(df: pd.DataFrame, intent: QueryIntent) -> List[str]:
    cols: List[str] = []
    for d in intent.dimensions:
        if d in df.columns:
            cols.append(d)
    if cols:
        return cols
    for c in df.columns:
        if str(c).endswith(
            ("_current", "_prior", "_yoy_delta", "_yoy_growth_pct")
        ):
            continue
        if pd.api.types.is_numeric_dtype(df[c]):
            continue
        cols.append(str(c))
        break
    return cols


def _row_label(df: pd.DataFrame, idx_label: Any, label_cols: List[str]) -> str:
    if not label_cols:
        return str(idx_label)
    row = df.loc[idx_label]
    parts = []
    for c in label_cols:
        v = row[c]
        if pd.isna(v):
            parts.append("—")
        else:
            parts.append(str(v).strip())
    return " / ".join(parts) if len(parts) > 1 else parts[0]


def _format_currency_value(val: float) -> str:
    return f"${val:,.0f}"


def _format_plain_number(val: float, spec: Optional[MetricSpec]) -> str:
    if spec and spec.format == "integer":
        return f"{val:,.0f}"
    if spec and spec.format == "percentage":
        return f"{val:+.1f}%"
    if spec and spec.format == "currency":
        return _format_currency_value(val)
    if abs(val - round(val)) < 1e-9:
        return f"{val:,.0f}"
    return f"{val:,.2f}"


def _format_value_for_insight(
    val: float, value_col: str, config: KnowledgeConfig
) -> str:
    base = _base_metric_from_column(value_col)
    spec = _metric_by_name(config, base) if base else None
    if spec and spec.format == "currency":
        return _format_currency_value(val)
    return _format_plain_number(val, spec)


def _format_growth_pct(val: float) -> str:
    """Human-readable signed percent (one decimal)."""
    if pd.isna(val):
        return "N/A"
    sign = "+" if val > 0 else ""
    return f"{sign}{val:.1f}%"


def detect_top_performer(
    df: pd.DataFrame,
    config: KnowledgeConfig,
    intent: QueryIntent,
    value_col: str,
) -> Optional[str]:
    if value_col not in df.columns or df.empty:
        return None
    series = pd.to_numeric(df[value_col], errors="coerce")
    valid = series.notna()
    if not valid.any():
        return None
    idx_label = series.idxmax()
    label_cols = _label_columns(df, intent)
    label = _row_label(df, idx_label, label_cols)
    val = float(series.loc[idx_label])
    vtxt = _format_value_for_insight(val, value_col, config)
    return f"{_ICON_TOP} {label} leads with {vtxt}"


def detect_best_growth(
    df: pd.DataFrame,
    intent: QueryIntent,
    growth_col: str,
) -> Optional[str]:
    if growth_col not in df.columns or df.empty:
        return None
    series = pd.to_numeric(df[growth_col], errors="coerce")
    valid = series.notna()
    if not valid.any():
        return None
    idx_label = series.idxmax()
    val = float(series.loc[idx_label])
    label_cols = _label_columns(df, intent)
    label = _row_label(df, idx_label, label_cols)
    if val > 0:
        return (
            f"{_ICON_GROW} {label} grew {_format_growth_pct(val)} YoY, strongest growth"
        )
    return f"{_ICON_GROW} {label} has the highest YoY change at {_format_growth_pct(val)}"


def detect_largest_decline(
    df: pd.DataFrame,
    intent: QueryIntent,
    growth_col: str,
) -> Optional[str]:
    if growth_col not in df.columns or df.empty:
        return None
    series = pd.to_numeric(df[growth_col], errors="coerce")
    valid = series.notna()
    if not valid.any() or int(valid.sum()) <= 1:
        return None
    idx_label = series.idxmin()
    val = float(series.loc[idx_label])
    if val >= 0:
        return None
    label_cols = _label_columns(df, intent)
    label = _row_label(df, idx_label, label_cols)
    return f"{_ICON_DECLINE} {label} declined {_format_growth_pct(val)} YoY"


def detect_significant_changes(
    df: pd.DataFrame,
    growth_col: str,
    threshold: float,
    intent: QueryIntent,
) -> Optional[str]:
    if growth_col not in df.columns or df.empty:
        return None
    series = pd.to_numeric(df[growth_col], errors="coerce")
    valid = series.notna()
    if not valid.any():
        return None
    sig = valid & (series.abs() >= threshold)
    count = int(sig.sum())
    if count == 0:
        return None
    dim_parts = [d for d in intent.dimensions if d in df.columns]
    dim_phrase = "-".join(dim_parts) if dim_parts else "category"
    thr = float(threshold)
    thr_s = str(int(thr)) if thr == int(thr) else str(thr)
    return (
        f"{_ICON_SIG} {count} {dim_phrase} combination(s) show significant "
        f"change (±{thr_s}% YoY)"
    )


def generate_insights(
    df: pd.DataFrame, config: KnowledgeConfig, intent: QueryIntent
) -> List[str]:
    """
    Produce up to four insight strings with icons and formatted numbers.

    Patterns: top value, best YoY %, worst YoY %, significant moves (threshold
    from ``business_rules.significance_threshold``, default 20). YoY bullets
    are omitted when no growth column exists or values are all missing.
    """
    if df is None or df.empty:
        return [f"{_ICON_SIG} No data rows to summarize."]

    value_col, growth_col = _infer_value_and_growth_columns(df, config)
    thr = _significance_threshold(config)

    candidates: List[str] = []
    if value_col:
        top = detect_top_performer(df, config, intent, value_col)
        if top:
            candidates.append(top)

    if growth_col:
        best = detect_best_growth(df, intent, growth_col)
        if best:
            candidates.append(best)
        worst = detect_largest_decline(df, intent, growth_col)
        if worst:
            candidates.append(worst)
        sig = detect_significant_changes(df, growth_col, thr, intent)
        if sig:
            candidates.append(sig)

    # De-duplicate while preserving order (normalize whitespace)
    seen = set()
    out: List[str] = []
    for c in candidates:
        key = re.sub(r"\s+", " ", c.strip())
        if key in seen:
            continue
        seen.add(key)
        out.append(c)
        if len(out) >= _MAX_INSIGHTS:
            break

    if not out:
        return [f"{_ICON_SIG} Not enough numeric detail to generate insights."]

    return out
