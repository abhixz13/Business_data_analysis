"""Natural language → structured QueryIntent using knowledge aliases and session memory."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple

from qbr_analyzer.knowledge_loader import KnowledgeConfig
from qbr_analyzer.session_memory import SessionMemory

_CHART_PATTERNS: List[Tuple[re.Pattern[str], str]] = [
    (re.compile(r"\b(bar)\s+chart\b", re.I), "bar"),
    (re.compile(r"\b(line)\s+chart\b", re.I), "line"),
    (re.compile(r"\b(heatmap)\b", re.I), "heatmap"),
    (re.compile(r"\b(pie)\s+chart\b", re.I), "pie"),
    (re.compile(r"\b(scatter)\s*(?:plot|chart)?\b", re.I), "scatter"),
]
_CHART_GENERIC = re.compile(
    r"\b(chart|graph|plot|visualize|visualise|visualization)\b", re.I
)

_BY_PHRASE = re.compile(r"\bby\s+([a-zA-Z0-9_]+)\b", re.I)

_YOY_PATTERNS = (
    re.compile(r"\byoy\b", re.I),
    re.compile(r"year\s*[- ]?over\s*[- ]?year", re.I),
    re.compile(r"\by\/y\b", re.I),
    re.compile(r"year\s+on\s+year", re.I),
)
_QOQ_PATTERNS = (
    re.compile(r"\bqoq\b", re.I),
    re.compile(r"quarter\s*[- ]?over\s*[- ]?quarter", re.I),
    re.compile(r"\bq\/q\b", re.I),
)


@dataclass
class QueryIntent:
    """Structured intent for SQL / insight generation."""

    dimensions: List[str] = field(default_factory=list)
    metrics: List[str] = field(default_factory=list)
    filters: Dict[str, Any] = field(default_factory=dict)
    time_period: Optional[str] = None
    time_comparison: Optional[str] = None
    aggregation: str = "sum"
    chart_requested: bool = False
    chart_type: Optional[str] = None
    raw_query: str = ""


def detect_chart_request(query: str) -> Tuple[bool, Optional[str]]:
    """Return whether a chart was requested and an optional chart type hint."""
    for pat, ctype in _CHART_PATTERNS:
        if pat.search(query):
            return True, ctype
    if _CHART_GENERIC.search(query):
        return True, "bar"
    return False, None


def _alias_lookup(config: KnowledgeConfig) -> Dict[str, str]:
    """Map lowercase user terms to primary column (first alias target)."""
    out: Dict[str, str] = {}
    for user_term, targets in config.aliases.items():
        if not targets:
            continue
        primary = targets[0]
        out[user_term.strip().lower()] = primary
        for syn in targets:
            out[str(syn).strip().lower()] = primary
    
    # Add common variations for better NLP
    if 'segment' not in out and 'SCMS_NAME' in config.columns:
        # Map segment variations to SCMS_NAME
        for var in ['segment', 'segments', 'customer segment', 'customer_segment']:
            out[var] = 'SCMS_NAME'
    
    if 'geography' not in out and 'LEVEL_1_NAME' in config.columns:
        # Map geography variations to LEVEL_1_NAME
        for var in ['geography', 'geographies', 'geo', 'region', 'regions']:
            out[var] = 'LEVEL_1_NAME'
    
    return out


def _dimension_key_to_column(config: KnowledgeConfig) -> Dict[str, str]:
    return {d.key.lower(): d.column for d in config.dimensions.values()}


def _resolve_term_to_column(
    term: str, config: KnowledgeConfig, session: SessionMemory
) -> Optional[str]:
    """Resolve *term* without prompting (session + aliases + dimensions + raw columns)."""
    t = term.strip().lower()
    if not t:
        return None
    learned = session.get_mapping(t)
    if learned:
        return learned
    aliases = _alias_lookup(config)
    if t in aliases:
        return aliases[t]
    dim_map = _dimension_key_to_column(config)
    if t in dim_map:
        return dim_map[t]
    if t.upper() in config.columns:
        return t.upper()
    # Metric names map to their fact column when user names a metric as a dimension-like token
    for m in config.metrics:
        if m.name.lower() == t:
            return m.column
    return None


def map_term_to_column(
    term: str, config: KnowledgeConfig, session: SessionMemory
) -> Optional[str]:
    """
    Map a user *term* to a column, prompting via ``input()`` when unknown.

    Learned choices are stored on *session* for subsequent queries.
    """
    resolved = _resolve_term_to_column(term, config, session)
    if resolved:
        return resolved

    t = term.strip()
    candidates = _clarification_candidates(config)
    print(f"❓ I don't recognize {t!r}. Did you mean:")
    for i, (label, _) in enumerate(candidates, start=1):
        print(f"  {i}. {label}")
    print(f"  {len(candidates) + 1}. Something else (type a column name)")

    choice = input("Enter a number or column name: ").strip()
    if not choice:
        return None

    if choice.isdigit():
        idx = int(choice)
        if 1 <= idx <= len(candidates):
            col = candidates[idx - 1][1]
            session.learn_mapping(t, col)
            return col
        if idx == len(candidates) + 1:
            raw = input("Column name: ").strip()
            if raw and (raw in config.columns or raw.upper() in config.columns):
                col = raw if raw in config.columns else raw.upper()
                session.learn_mapping(t, col)
                return col
        return None

    col = choice if choice in config.columns else choice.upper()
    if col in config.columns:
        session.learn_mapping(t, col)
        return col
    return None


def _clarification_candidates(config: KnowledgeConfig) -> List[Tuple[str, str]]:
    rows: List[Tuple[str, str]] = []
    for dim in sorted(config.dimensions.values(), key=lambda d: d.key):
        rows.append((f"{dim.key} ({dim.column})", dim.column))
    seen = {c for _, c in rows}
    br = config.business_rules or {}
    kd = br.get("key_dimensions") or []
    if isinstance(kd, list):
        for col in kd:
            if isinstance(col, str) and col not in seen:
                rows.append((col, col))
                seen.add(col)
    return rows


def _fiscal_calendar(config: KnowledgeConfig) -> Dict[str, Any]:
    ex = config.extensions or {}
    raw = ex.get("fiscal_calendar")
    return dict(raw) if isinstance(raw, dict) else {}


def _get_latest_n_quarters(config: KnowledgeConfig, n: int) -> List[int]:
    """
    Query the DuckDB cache to get the latest N quarters dynamically.
    
    Returns list of FISCAL_QUARTER_ID values in descending order (newest first).
    """
    try:
        import duckdb
        db_path = config.duckdb_path
        table = config.table_name
        primary_col = config.time_config.primary_column
        
        conn = duckdb.connect(db_path, read_only=True)
        query = f'SELECT DISTINCT "{primary_col}" FROM {table} ORDER BY "{primary_col}" DESC LIMIT {n}'
        result = conn.execute(query).fetchall()
        conn.close()
        
        return [row[0] for row in result if row[0] is not None]
    except Exception as e:
        # Silently fail - time parsing will return None
        return []


def _parse_fiscal_quarters(
    config: KnowledgeConfig, query: str, time_comparison: Optional[str]
) -> Tuple[Optional[str], List[int]]:
    """
    Parse expressions like ``Q3 FY26``, ``last 5 quarters``, ``latest 3 quarters`` 
    using ``extensions.fiscal_calendar`` and dynamic quarter lookup.

    Returns a display label and one or more ``FISCAL_QUARTER_ID`` values (YoY adds prior year).
    """
    # Check for "last N quarters" or "latest N quarters"
    last_n_match = re.search(r"\b(?:last|latest|recent)\s+(\d+)\s+quarters?\b", query, re.I)
    if last_n_match:
        n = int(last_n_match.group(1))
        quarter_ids = _get_latest_n_quarters(config, n)
        if quarter_ids:
            return f"Latest {n} quarters", quarter_ids
    
    # Original single quarter parsing
    cal = _fiscal_calendar(config)
    m1 = re.search(r"\bq\s*([1-4])\b\s*(?:fy\s*)?(\d{2,4})\b", query, re.I)
    if m1:
        q_digit, y_raw = m1.group(1), m1.group(2)
    else:
        m2 = re.search(r"(?:fy\s*)?(\d{2,4})\s*\bq\s*([1-4])\b", query, re.I)
        if not m2:
            return None, []
        y_raw, q_digit = m2.group(1), m2.group(2)

    yy_short = y_raw[-2:] if len(y_raw) == 4 else y_raw
    key = f"fy{yy_short}_q{q_digit}"
    entry = cal.get(key)
    if not isinstance(entry, list) or not entry:
        return None, []

    qid = entry[0]
    if not isinstance(qid, int):
        return None, []

    label = str(entry[1]) if len(entry) > 1 else f"Q{q_digit} FY{y_raw}"
    display = f"Q{q_digit} FY{y_raw}"
    ids = [qid]

    if time_comparison and time_comparison.lower() == "yoy":
        year = qid // 10
        quarter = qid % 10
        prior = (year - 1) * 10 + quarter
        ids = sorted({prior, qid})

    return display or label, ids


def _detect_time_comparison(query: str) -> Optional[str]:
    """Detect YoY / QoQ intent using query text."""
    if any(p.search(query) for p in _YOY_PATTERNS):
        return "yoy"
    if any(p.search(query) for p in _QOQ_PATTERNS):
        return "qoq"
    return None


def _detect_aggregation(query: str) -> str:
    ql = query.lower()
    if re.search(r"\b(average|avg|mean)\b", ql):
        return "avg"
    if re.search(r"\bcount\b", ql):
        return "count"
    return "sum"


def _extract_product_filters(config: KnowledgeConfig, query: str) -> Dict[str, Any]:
    """Apply dimension ``filter_presets`` when preset keys appear in the query."""
    out: Dict[str, Any] = {}
    for dim in config.dimensions.values():
        if not dim.filter_presets:
            continue
        col = dim.column
        items = sorted(
            dim.filter_presets.items(),
            key=lambda kv: len(kv[0]),
            reverse=True,
        )
        for preset_key, sql_frag in items:
            if preset_key == "All":
                continue
            if not re.search(rf"(?i)\b{re.escape(preset_key)}\b", query):
                continue
            if isinstance(sql_frag, str):
                m = re.search(
                    rf'"{re.escape(col)}"\s*=\s*\'([^\']*)\'',
                    sql_frag,
                    re.I,
                )
                if not m:
                    m = re.search(
                        rf"{re.escape(col)}\s*=\s*'([^']*)'",
                        sql_frag,
                        re.I,
                    )
                if m:
                    out[col] = m.group(1)
                else:
                    out[f"{dim.key}_filter"] = {preset_key: sql_frag}
            break
    return out


def _default_metric_name(config: KnowledgeConfig) -> Optional[str]:
    br = config.business_rules or {}
    primary = br.get("primary_metric")
    if not isinstance(primary, str):
        return None
    for m in config.metrics:
        if m.column == primary:
            return m.name
    return None


def _extract_metrics(query: str, config: KnowledgeConfig) -> List[str]:
    ql = query.lower()
    names = sorted((m.name for m in config.metrics), key=len, reverse=True)
    found: List[str] = []
    for name in names:
        if re.search(rf"\b{re.escape(name)}\b", ql):
            found.append(name)
    aliases = _alias_lookup(config)
    for m in config.metrics:
        for term, col in aliases.items():
            if col != m.column:
                continue
            if re.search(rf"\b{re.escape(term)}\b", ql):
                if m.name not in found:
                    found.append(m.name)
    return found


def _extract_dimensions(
    query: str, config: KnowledgeConfig, session: SessionMemory
) -> List[str]:
    """
    Extract dimensions from query using 'by' phrases and multi-word aliases.
    
    Handles patterns like:
    - "by geography"
    - "by customer segment" 
    - "by geography and segment"
    - "by geo and customer type"
    """
    cols: List[str] = []
    seen: set[str] = set()
    
    # Build alias lookup
    alias_map = _alias_lookup(config)
    
    # First, try to match multi-word phrases (e.g., "customer segment")
    # Extract everything after "by" until next "and", "for", "with", or end
    by_phrase_pattern = re.compile(
        r'\bby\s+((?:[a-zA-Z0-9_]+(?:\s+and\s+|\s*,\s*)?)+)',
        re.I
    )
    
    for match in by_phrase_pattern.finditer(query):
        phrase = match.group(1).strip()
        # Split on "and" or comma to get individual dimension terms
        terms = re.split(r'\s+and\s+|\s*,\s*', phrase, flags=re.I)
        
        for term in terms:
            term = term.strip().lower()
            if not term:
                continue
            
            # Try exact multi-word match first (e.g., "customer segment")
            col = None
            if term in alias_map:
                col = alias_map[term]
            else:
                # Try resolving via session/dimensions
                col = _resolve_term_to_column(term, config, session)
            
            if not col:
                # Prompt user if still unknown
                col = map_term_to_column(term, config, session)
            
            if col and col not in seen:
                # Avoid treating metric columns as grouping dimensions unless explicit
                metric_cols = {x.column for x in config.metrics}
                if col in metric_cols and term in {x.name.lower() for x in config.metrics}:
                    continue
                seen.add(col)
                cols.append(col)
    
    return cols


def parse_query(
    query: str, config: KnowledgeConfig, session: SessionMemory
) -> QueryIntent:
    """Parse natural language into a :class:`QueryIntent` (may prompt via ``input()``)."""
    raw = query.strip()
    chart_requested, chart_type = detect_chart_request(raw)
    time_comparison = _detect_time_comparison(raw)
    time_period, quarter_ids = _parse_fiscal_quarters(config, raw, time_comparison)

    filters: Dict[str, Any] = {}
    filters.update(_extract_product_filters(config, raw))

    primary_col = config.time_config.primary_column
    if quarter_ids:
        if len(quarter_ids) == 1:
            filters[primary_col] = quarter_ids[0]
        else:
            filters[primary_col] = list(quarter_ids)

    metrics = _extract_metrics(raw, config)
    if not metrics:
        fallback = _default_metric_name(config)
        if fallback:
            metrics = [fallback]

    dimensions = _extract_dimensions(raw, config, session)
    aggregation = _detect_aggregation(raw)

    return QueryIntent(
        dimensions=dimensions,
        metrics=metrics,
        filters=filters,
        time_period=time_period,
        time_comparison=time_comparison,
        aggregation=aggregation,
        chart_requested=chart_requested,
        chart_type=chart_type,
        raw_query=raw,
    )
