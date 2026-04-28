"""QBR Analyzer package."""

from qbr_analyzer.knowledge_loader import (
    ColumnSpec,
    DimensionSpec,
    KnowledgeConfig,
    KnowledgeValidationError,
    MetricSpec,
    TimeComparison,
    TimeConfig,
    ValidationResult,
    load_active_dataset,
    load_dataset,
    validate_knowledge_file,
)
from qbr_analyzer.query_parser import (
    QueryIntent,
    detect_chart_request,
    map_term_to_column,
    parse_query,
)
from qbr_analyzer.session_memory import (
    SessionMemory,
    load_session,
    save_session,
)
from qbr_analyzer.duckdb_engine import (
    build_sql,
    calculate_derived_metrics,
    calculate_yoy,
    execute_query,
    execute_sql,
    get_table_row_count,
)
from qbr_analyzer.insight_generator import (
    detect_best_growth,
    detect_largest_decline,
    detect_significant_changes,
    detect_top_performer,
    generate_insights,
)
from qbr_analyzer.output_formatter import (
    apply_formatting,
    display_results,
    format_table,
    generate_chart,
    select_chart_type,
)

__all__ = [
    "ColumnSpec",
    "DimensionSpec",
    "KnowledgeConfig",
    "KnowledgeValidationError",
    "MetricSpec",
    "QueryIntent",
    "SessionMemory",
    "TimeComparison",
    "TimeConfig",
    "ValidationResult",
    "detect_chart_request",
    "load_active_dataset",
    "load_dataset",
    "load_session",
    "map_term_to_column",
    "parse_query",
    "save_session",
    "validate_knowledge_file",
    "build_sql",
    "calculate_derived_metrics",
    "calculate_yoy",
    "detect_best_growth",
    "detect_largest_decline",
    "detect_significant_changes",
    "detect_top_performer",
    "display_results",
    "execute_query",
    "execute_sql",
    "get_table_row_count",
    "format_table",
    "generate_chart",
    "generate_insights",
    "apply_formatting",
    "select_chart_type",
]
