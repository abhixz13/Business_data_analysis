"""Format analysis tables (itables) and charts (plotly); notebook display helpers."""

from __future__ import annotations

from typing import Any, List, Optional, Sequence, Tuple

import pandas as pd

from qbr_analyzer.knowledge_loader import KnowledgeConfig, MetricSpec
from qbr_analyzer.query_parser import QueryIntent


def _metric_by_name(config: KnowledgeConfig, name: str) -> Optional[MetricSpec]:
    for m in config.metrics:
        if m.name == name:
            return m
    return None


def _base_metric_from_column(col: str) -> Optional[str]:
    for suf in ("_yoy_growth_pct", "_yoy_delta", "_current", "_prior"):
        if str(col).endswith(suf):
            return str(col)[: -len(suf)]
    return None


def _format_spec_for_column(col: str, config: KnowledgeConfig) -> Optional[str]:
    base = _base_metric_from_column(col)
    if not base:
        return None
    spec = _metric_by_name(config, base)
    if not spec:
        return None
    if str(col).endswith("_yoy_growth_pct") or spec.format == "percentage":
        return "percentage"
    if str(col).endswith("_yoy_delta") or str(col).endswith("_current"):
        return spec.format
    if str(col).endswith("_prior"):
        return spec.format
    return spec.format


def _infer_format_kind(col: str, config: KnowledgeConfig) -> str:
    kind = _format_spec_for_column(col, config)
    if kind:
        return kind
    c = str(col).lower()
    if "pct" in c or "percent" in c or c.endswith("_yoy_growth_pct"):
        return "percentage"
    return "number"


def apply_formatting(
    df: pd.DataFrame, column: str, format_type: str
) -> pd.Series:
    """Return a display-ready string series for *column* (copy-safe)."""
    s = pd.to_numeric(df[column], errors="coerce")
    if format_type == "currency":
        return s.map(lambda v: "" if pd.isna(v) else f"${v:,.0f}")
    if format_type == "percentage":
        return s.map(lambda v: "" if pd.isna(v) else f"{v:.1f}%")
    if format_type == "integer":
        return s.map(lambda v: "" if pd.isna(v) else f"{v:,.0f}")
    return s.map(lambda v: "" if pd.isna(v) else f"{v:,.2f}")


def _growth_style_bg(val: Any) -> str:
    if pd.isna(val):
        return ""
    try:
        x = float(val)
    except (TypeError, ValueError):
        return ""
    if x > 0:
        return "background-color: #d4edda; color: #155724"
    if x < 0:
        return "background-color: #f8d7da; color: #721c24"
    return ""


def format_table(df: pd.DataFrame, config: KnowledgeConfig) -> str:
    """
    Build an interactive HTML table via itables (sorting, search, paging).

    Currency / percent / integer styling follows metric definitions; YoY %
    columns get green/red backgrounds. Returns an HTML fragment string.
    """
    if df.empty:
        from itables import to_html_datatable

        return to_html_datatable(
            pd.DataFrame({"Message": ["No rows to display."]}),
            caption=None,
        )

    display_df = df.copy()
    styler = display_df.style

    growth_cols = [c for c in display_df.columns if str(c).endswith("_yoy_growth_pct")]
    for gc in growth_cols:
        if pd.api.types.is_numeric_dtype(display_df[gc]):
            styler = styler.map(_growth_style_bg, subset=[gc])

    for col in display_df.columns:
        if not pd.api.types.is_numeric_dtype(display_df[col]):
            continue
        if col in growth_cols:
            styler = styler.format("{:.1f}%", subset=[col], na_rep="—")
            continue
        kind = _infer_format_kind(str(col), config)
        if kind == "currency":
            styler = styler.format("${:,.0f}", subset=[col], na_rep="—")
        elif kind == "percentage":
            styler = styler.format("{:.1f}%", subset=[col], na_rep="—")
        elif kind == "integer":
            styler = styler.format("{:,.0f}", subset=[col], na_rep="—")
        else:
            styler = styler.format("{:,.2f}", subset=[col], na_rep="—")

    from itables import to_html_datatable

    return to_html_datatable(
        styler,
        caption=None,
        allow_html=True,
        use_to_html=True,
    )


def select_chart_type(df: pd.DataFrame, intent: QueryIntent, config: KnowledgeConfig) -> str:
    """Choose chart kind from intent hint and data shape."""
    if intent.chart_type in ("line", "bar", "heatmap", "scatter", "pie"):
        # User / parser hint wins when data can support it
        hint = intent.chart_type
    else:
        hint = None

    dims_present = [d for d in intent.dimensions if d in df.columns]
    num_dimensions = len(dims_present)
    num_metrics = len(intent.metrics)
    has_time = intent.time_period is not None
    tcol = config.time_config.primary_column
    dcol = config.time_config.display_column
    time_in_df = tcol in df.columns or dcol in df.columns

    if hint == "heatmap" or (num_dimensions >= 2 and num_metrics == 1):
        return "heatmap"
    if hint == "line" or (has_time and num_metrics == 1 and time_in_df):
        return "line"
    if num_metrics > 1:
        return "grouped_bar"
    if num_dimensions == 1 and num_metrics == 1:
        return "bar"
    if hint == "bar":
        return "bar"
    return "bar"


def _resolve_y_columns(df: pd.DataFrame, intent: QueryIntent) -> List[str]:
    cols: List[str] = []
    for m in intent.metrics:
        cur = f"{m}_current"
        if cur in df.columns:
            cols.append(cur)
        elif m in df.columns:
            cols.append(m)
    if not cols:
        numeric = [
            c
            for c in df.columns
            if pd.api.types.is_numeric_dtype(df[c])
            and not str(c).endswith("_yoy_growth_pct")
        ]
        if numeric:
            cols.append(str(numeric[0]))
    return cols


def _resolve_x_column(df: pd.DataFrame, intent: QueryIntent, chart_kind: str) -> Optional[str]:
    for d in intent.dimensions:
        if d in df.columns:
            return d
    if chart_kind == "line":
        return None
    for c in df.columns:
        if str(c).endswith("_yoy_growth_pct"):
            continue
        if pd.api.types.is_numeric_dtype(df[c]):
            continue
        return str(c)
    return None


def generate_chart(
    df: pd.DataFrame,
    intent: QueryIntent,
    config: KnowledgeConfig,
) -> Optional[Any]:
    """
    Build an interactive plotly figure, or ``None`` if there is nothing to plot.

    Uses plotly express; mode bar includes download where supported.
    """
    if df.empty or not intent.metrics:
        return None

    import plotly.express as px
    import plotly.graph_objects as go

    kind = select_chart_type(df, intent, config)
    dims_present = [d for d in intent.dimensions if d in df.columns]

    if kind == "heatmap" and len(dims_present) < 2:
        kind = "bar"

    if kind == "heatmap" and len(dims_present) >= 2:
        y_col = _resolve_y_columns(df, intent)
        if not y_col:
            return None
        value_col = y_col[0]
        try:
            pivot = df.pivot_table(
                index=dims_present[1],
                columns=dims_present[0],
                values=value_col,
                aggfunc="sum",
            )
        except Exception:
            return None
        fig = px.imshow(
            pivot,
            labels=dict(x=dims_present[0], y=dims_present[1], color=value_col),
            aspect="auto",
            title="Heatmap",
        )
        fig.update_layout(template="plotly_white")
        return fig

    if kind == "line" and len(dims_present) >= 1:
        y_cols = _resolve_y_columns(df, intent)
        if not y_cols:
            return None
        x_name = config.time_config.display_column
        if x_name not in df.columns:
            x_name = config.time_config.primary_column
        if x_name not in df.columns:
            kind = "bar"
        else:
            fig = px.line(
                df.sort_values(x_name),
                x=x_name,
                y=y_cols[0],
                color=dims_present[0] if dims_present else None,
                markers=True,
                title=f"{y_cols[0]} over time",
            )
            fig.update_layout(template="plotly_white", hovermode="x unified")
            return fig

    x_col = _resolve_x_column(df, intent, kind)
    y_cols = _resolve_y_columns(df, intent)
    if not y_cols or x_col is None:
        return None

    if kind == "grouped_bar" and len(y_cols) > 1:
        fig = go.Figure()
        for yc in y_cols:
            fig.add_trace(
                go.Bar(name=yc, x=df[x_col], y=pd.to_numeric(df[yc], errors="coerce"))
            )
        fig.update_layout(
            barmode="group",
            template="plotly_white",
            title="Comparison",
            xaxis_title=x_col,
        )
        return fig

    y_col = y_cols[0]
    fig = px.bar(
        df,
        x=x_col,
        y=y_col,
        title=f"{y_col} by {x_col}",
    )
    fig.update_traces(hovertemplate="%{x}<br>%{y:,.0f}<extra></extra>")
    fig.update_layout(template="plotly_white", xaxis_title=x_col, yaxis_title=y_col)
    return fig


def display_results(
    insights: Sequence[str],
    table: str,
    chart: Optional[Any],
) -> None:
    """
    Show insights, HTML table, and optional plotly figure in a Jupyter notebook.

    Falls back to plain-text output when IPython is not available.
    """
    import sys

    if "IPython" in sys.modules:
        from IPython.display import HTML, Markdown, display

        display(HTML("<hr><h2>📊 KEY INSIGHTS</h2><hr>"))
        for line in insights:
            display(Markdown(f"• **{line}**"))
        display(HTML("<br><hr><h2>📋 DATA TABLE</h2><hr>"))
        display(HTML(table))
        if chart is not None:
            display(HTML("<br><hr><h2>📈 CHART</h2><hr>"))
            chart.show()
        return

    print("--- KEY INSIGHTS ---")
    for line in insights:
        print(f"• {line}")
    print("\n--- DATA TABLE (HTML length) ---\n", len(table), "chars")
    if chart is not None:
        print("\n--- CHART ---\n", chart)
