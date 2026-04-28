"""Load and validate dataset knowledge files (YAML frontmatter in Markdown)."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional, Set, Tuple, Union

import duckdb
import frontmatter

REQUIRED_TOP_LEVEL_SECTIONS = frozenset(
    {"dataset", "columns", "aliases", "metrics", "time", "dimensions"}
)

VALID_AGGREGATIONS = frozenset({"sum", "avg", "count", "count_distinct", "min", "max"})

# DuckDB logical types acceptable for knowledge "temporal" columns
_TEMPORAL_DUCK_TYPES = frozenset(
    {
        "INTEGER",
        "BIGINT",
        "SMALLINT",
        "TINYINT",
        "HUGEINT",
        "UBIGINT",
        "USMALLINT",
        "UINTEGER",
        "UTINYINT",
        "DATE",
        "TIME",
        "TIMESTAMP",
        "TIMESTAMP WITH TIME ZONE",
        "TIMESTAMP_NS",
        "TIMESTAMP_MS",
        "TIMESTAMP_SEC",
        "TIMESTAMPTZ",
    }
)


@dataclass
class ValidationResult:
    """Outcome of validating a knowledge config against DuckDB (and structure)."""

    ok: bool
    errors: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)


@dataclass
class ColumnSpec:
    """Column inventory entry from the knowledge file."""

    name: str
    type: str
    description: str
    sample_values: Optional[List[Any]] = None
    nullable: bool = True
    allow_negative: Optional[bool] = None
    extra: Dict[str, Any] = field(default_factory=dict)


@dataclass
class MetricSpec:
    """Metric definition with aggregation and formatting."""

    name: str
    column: str
    aggregation: str
    format: str
    description: str


@dataclass
class TimeComparison:
    """Time comparison preset (e.g. YoY)."""

    type: str
    label: str
    formula: str


@dataclass
class TimeConfig:
    """Time dimension configuration."""

    primary_column: str
    display_column: str
    full_label_column: str
    type: str
    fiscal_year_start_month: int
    comparisons: List[TimeComparison] = field(default_factory=list)


@dataclass
class DimensionSpec:
    """Grouping / filter dimension."""

    key: str
    column: str
    type: str
    description: str
    hierarchy: Optional[List[str]] = None
    filter_presets: Optional[Dict[str, str]] = None


@dataclass
class KnowledgeConfig:
    """Parsed, validated-ready dataset knowledge."""

    dataset_name: str
    duckdb_path: str
    table_name: str
    columns: Dict[str, ColumnSpec]
    aliases: Dict[str, List[str]]
    metrics: List[MetricSpec]
    time_config: TimeConfig
    dimensions: Dict[str, DimensionSpec]
    business_rules: Dict[str, Any]
    extensions: Dict[str, Any]
    # Helpful metadata (not always in spec diagram but present in YAML)
    dataset_description: str = ""
    dataset_version: str = ""
    excel_path: Optional[str] = None
    active: bool = False
    knowledge_file_path: Optional[str] = None
    data_quality: Dict[str, Any] = field(default_factory=dict)
    derived_metrics: Dict[str, Any] = field(default_factory=dict)


class KnowledgeValidationError(Exception):
    """Raised when knowledge validation fails (see `.result`)."""

    def __init__(self, message: str, result: ValidationResult):
        super().__init__(message)
        self.result = result


def _find_project_root(start: Optional[Path] = None) -> Path:
    """Locate repo root using `.agents/datasets/dataset_registry.json` or CWD."""
    env = __import__("os").environ.get("QBR_PROJECT_ROOT")
    if env:
        return Path(env).resolve()
    cur = (start or Path.cwd()).resolve()
    for path in [cur, *cur.parents]:
        if (path / ".agents" / "datasets" / "dataset_registry.json").exists():
            return path
    return cur


def _default_registry_path(project_root: Path) -> Path:
    return project_root / ".agents" / "datasets" / "dataset_registry.json"


def _safe_table_identifier(name: str) -> bool:
    return bool(name) and bool(re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", name))


def _resolve_path(project_root: Path, p: Union[str, Path]) -> Path:
    path = Path(p)
    if path.is_absolute():
        return path.resolve()
    return (project_root / path).resolve()


def _read_registry(project_root: Path) -> dict:
    reg_path = _default_registry_path(project_root)
    if not reg_path.is_file():
        raise FileNotFoundError(
            f"Dataset registry not found at {reg_path}. "
            "Set QBR_PROJECT_ROOT or run from the QBR_analysis repo."
        )
    with reg_path.open(encoding="utf-8") as f:
        return json.load(f)


def _registry_entry_for_name(registry: Mapping[str, Any], dataset_name: str) -> dict:
    for entry in registry.get("datasets", []):
        if entry.get("name") == dataset_name:
            return entry
    names = [e.get("name") for e in registry.get("datasets", [])]
    raise KeyError(f"Dataset {dataset_name!r} not in registry. Known: {names}")


def _parse_column_spec(col_name: str, raw: Any) -> ColumnSpec:
    if not isinstance(raw, Mapping):
        raise ValueError(f"columns[{col_name!r}] must be a mapping, got {type(raw).__name__}")
    desc = raw.get("description", "")
    if not isinstance(desc, str):
        desc = str(desc)
    ctype = raw.get("type", "")
    if not isinstance(ctype, str):
        ctype = str(ctype)
    sample = raw.get("sample_values")
    if sample is not None and not isinstance(sample, list):
        sample = list(sample) if isinstance(sample, (tuple, set)) else [sample]
    nullable = bool(raw.get("nullable", True))
    allow_neg = raw.get("allow_negative")
    if allow_neg is not None:
        allow_neg = bool(allow_neg)
    known = {"type", "description", "sample_values", "nullable", "allow_negative"}
    extra = {k: v for k, v in raw.items() if k not in known}
    return ColumnSpec(
        name=col_name,
        type=ctype,
        description=desc,
        sample_values=sample,
        nullable=nullable,
        allow_negative=allow_neg,
        extra=extra,
    )


def _parse_time_config(raw: Any) -> TimeConfig:
    if not isinstance(raw, Mapping):
        raise ValueError("'time' must be a mapping")
    comps_raw = raw.get("comparisons") or []
    comparisons: List[TimeComparison] = []
    if isinstance(comps_raw, list):
        for item in comps_raw:
            if not isinstance(item, Mapping):
                continue
            comparisons.append(
                TimeComparison(
                    type=str(item.get("type", "")),
                    label=str(item.get("label", "")),
                    formula=str(item.get("formula", "")),
                )
            )
    return TimeConfig(
        primary_column=str(raw.get("primary_column", "")),
        display_column=str(raw.get("display_column", "")),
        full_label_column=str(raw.get("full_label_column", "")),
        type=str(raw.get("type", "")),
        fiscal_year_start_month=int(raw.get("fiscal_year_start_month", 1)),
        comparisons=comparisons,
    )


def _parse_dimensions(raw: Any) -> Dict[str, DimensionSpec]:
    if not isinstance(raw, Mapping):
        raise ValueError("'dimensions' must be a mapping")
    out: Dict[str, DimensionSpec] = {}
    for key, val in raw.items():
        if not isinstance(val, Mapping):
            raise ValueError(f"dimensions[{key!r}] must be a mapping")
        hier = val.get("hierarchy")
        if hier is not None and not isinstance(hier, list):
            hier = list(hier)
        presets = val.get("filter_presets")
        if presets is not None and not isinstance(presets, Mapping):
            raise ValueError(f"dimensions[{key!r}].filter_presets must be a mapping")
        preset_dict = dict(presets) if presets else None
        out[str(key)] = DimensionSpec(
            key=str(key),
            column=str(val.get("column", "")),
            type=str(val.get("type", "")),
            description=str(val.get("description", "")),
            hierarchy=hier,
            filter_presets=preset_dict,
        )
    return out


def _parse_metrics(raw: Any) -> List[MetricSpec]:
    if not isinstance(raw, list):
        raise ValueError("'metrics' must be a list")
    metrics: List[MetricSpec] = []
    for i, item in enumerate(raw):
        if not isinstance(item, Mapping):
            raise ValueError(f"metrics[{i}] must be a mapping")
        metrics.append(
            MetricSpec(
                name=str(item.get("name", "")),
                column=str(item.get("column", "")),
                aggregation=str(item.get("aggregation", "")).lower(),
                format=str(item.get("format", "")),
                description=str(item.get("description", "")),
            )
        )
    return metrics


def _parse_aliases(raw: Any) -> Dict[str, List[str]]:
    if not isinstance(raw, Mapping):
        raise ValueError("'aliases' must be a mapping")
    out: Dict[str, List[str]] = {}
    for k, v in raw.items():
        if isinstance(v, list):
            out[str(k)] = [str(x) for x in v]
        elif isinstance(v, str):
            out[str(k)] = [v]
        else:
            raise ValueError(f"aliases[{k!r}] must be a list or string")
    return out


def _build_knowledge_config(
    meta: Mapping[str, Any],
    *,
    knowledge_file_path: Optional[Path],
    resolved_duckdb: str,
    table_name: str,
) -> KnowledgeConfig:
    ds = meta.get("dataset")
    if not isinstance(ds, Mapping):
        raise ValueError("'dataset' must be a mapping")
    source = ds.get("source")
    if not isinstance(source, Mapping):
        raise ValueError("dataset.source must be a mapping")

    columns_raw = meta.get("columns", {})
    if not isinstance(columns_raw, Mapping):
        raise ValueError("'columns' must be a mapping")
    columns = {str(k): _parse_column_spec(str(k), v) for k, v in columns_raw.items()}

    return KnowledgeConfig(
        dataset_name=str(ds.get("name", "")),
        dataset_description=str(ds.get("description", "")),
        dataset_version=str(ds.get("version", "")),
        duckdb_path=resolved_duckdb,
        table_name=table_name,
        excel_path=str(source.get("excel")) if source.get("excel") else None,
        active=bool(ds.get("active", False)),
        columns=columns,
        aliases=_parse_aliases(meta.get("aliases", {})),
        metrics=_parse_metrics(meta.get("metrics", [])),
        time_config=_parse_time_config(meta.get("time", {})),
        dimensions=_parse_dimensions(meta.get("dimensions", {})),
        business_rules=dict(meta.get("business_rules") or {})
        if isinstance(meta.get("business_rules"), Mapping)
        else {},
        extensions=dict(meta.get("extensions") or {})
        if isinstance(meta.get("extensions"), Mapping)
        else {},
        data_quality=dict(meta.get("data_quality") or {})
        if isinstance(meta.get("data_quality"), Mapping)
        else {},
        derived_metrics=dict(meta.get("derived_metrics") or {})
        if isinstance(meta.get("derived_metrics"), Mapping)
        else {},
        knowledge_file_path=str(knowledge_file_path) if knowledge_file_path else None,
    )


def _collect_referenced_columns(config: KnowledgeConfig) -> Set[str]:
    refs: Set[str] = set(config.columns.keys())
    for m in config.metrics:
        if m.column:
            refs.add(m.column)
    t = config.time_config
    for c in (t.primary_column, t.display_column, t.full_label_column):
        if c:
            refs.add(c)
    for dim in config.dimensions.values():
        if dim.column:
            refs.add(dim.column)
        if dim.hierarchy:
            refs.update(dim.hierarchy)
    for targets in config.aliases.values():
        if targets:
            refs.add(targets[0])
    return refs


def _check_duplicate_aliases(aliases: Dict[str, List[str]]) -> List[str]:
    errors: List[str] = []
    term_to_primary: Dict[str, str] = {}
    for user_term, targets in aliases.items():
        if not targets:
            errors.append(f"aliases[{user_term!r}] must have at least one entry (primary column).")
            continue
        primary = targets[0]
        terms_to_register = [user_term, *targets]
        for term in terms_to_register:
            if not term:
                continue
            prev = term_to_primary.get(term)
            if prev is not None and prev != primary:
                errors.append(
                    f"Duplicate alias term {term!r}: maps to both {prev!r} and {primary!r}. "
                    "Remove or rename the conflicting entry."
                )
            else:
                term_to_primary[term] = primary
    return errors


def _duckdb_column_types(conn: duckdb.DuckDBPyConnection, table: str) -> Dict[str, str]:
    rows = conn.execute(
        """
        SELECT column_name, data_type
        FROM information_schema.columns
        WHERE table_name = ?
        ORDER BY ordinal_position
        """,
        [table],
    ).fetchall()
    return {str(r[0]): str(r[1]).upper() for r in rows}


def validate_knowledge_file(
    config: KnowledgeConfig, conn: duckdb.DuckDBPyConnection
) -> ValidationResult:
    """
    Validate knowledge config: required structure, aggregations, aliases,
    DuckDB columns, temporal types, and filter-preset SQL.
    """
    errors: List[str] = []
    warnings: List[str] = []

    if not config.dataset_name:
        errors.append("dataset.name is required.")
    if not config.table_name:
        errors.append("dataset.source.table_name is required.")
    elif not _safe_table_identifier(config.table_name):
        errors.append(
            f"table_name {config.table_name!r} must be a simple identifier [A-Za-z_][A-Za-z0-9_]*."
        )
    if not config.duckdb_path:
        errors.append("dataset.source.duckdb is required.")

    if not config.columns:
        errors.append("At least one column must be declared under 'columns'.")

    errors.extend(_check_duplicate_aliases(config.aliases))

    seen_metric_names: Set[str] = set()
    for m in config.metrics:
        if not m.name:
            errors.append("Each metric requires a non-empty 'name'.")
        elif m.name in seen_metric_names:
            errors.append(f"Duplicate metric name {m.name!r}.")
        else:
            seen_metric_names.add(m.name)
        if m.aggregation not in VALID_AGGREGATIONS:
            errors.append(
                f"Metric {m.name!r}: invalid aggregation {m.aggregation!r}. "
                f"Allowed: {sorted(VALID_AGGREGATIONS)}."
            )

    # DuckDB checks
    table = config.table_name
    if table and _safe_table_identifier(table):
        try:
            exists = conn.execute(
                "SELECT 1 FROM information_schema.tables WHERE table_name = ?",
                [table],
            ).fetchone()
        except duckdb.Error as exc:
            errors.append(f"Could not inspect DuckDB metadata: {exc}")
            exists = None
        if not exists:
            errors.append(
                f"DuckDB table {table!r} not found. Create it or fix dataset.source.table_name."
            )
        else:
            db_cols = _duckdb_column_types(conn, table)
            if not db_cols:
                warnings.append(
                    f"Table {table!r} has no columns reported in information_schema (empty or unusual)."
                )
            referenced = _collect_referenced_columns(config)
            for col in sorted(referenced):
                if col not in db_cols:
                    errors.append(
                        f"Column {col!r} is referenced in the knowledge file but not in DuckDB table {table!r}. "
                        f"Add the column to the table or fix the knowledge file."
                    )

            # Temporal type checks for declared temporal columns
            for col_name, cspec in config.columns.items():
                if cspec.type != "temporal":
                    continue
                dt = db_cols.get(col_name)
                if not dt:
                    continue
                if dt not in _TEMPORAL_DUCK_TYPES:
                    errors.append(
                        f"Column {col_name!r} is typed 'temporal' in the knowledge file but DuckDB "
                        f"has data_type {dt!r}. Expected a date, timestamp, or integer-like type."
                    )

            # Filter preset SQL
            for dim_key, dim in config.dimensions.items():
                if not dim.filter_presets:
                    continue
                for preset_name, sql_frag in dim.filter_presets.items():
                    if not sql_frag or not sql_frag.strip():
                        errors.append(
                            f"dimensions[{dim_key!r}].filter_presets[{preset_name!r}] is empty."
                        )
                        continue
                    try:
                        conn.execute(
                            f'SELECT 1 FROM "{table}" AS _k WHERE ({sql_frag}) LIMIT 0'
                        )
                    except duckdb.Error as exc:
                        errors.append(
                            f"dimensions[{dim_key!r}].filter_presets[{preset_name!r}]: invalid SQL ({exc}). "
                            "Fix the expression so it can be used in a WHERE clause."
                        )

    ok = len(errors) == 0
    return ValidationResult(ok=ok, errors=errors, warnings=warnings)


def _load_knowledge_markdown(path: Path) -> Tuple[Dict[str, Any], str]:
    if not path.is_file():
        raise FileNotFoundError(f"Knowledge file not found: {path}")
    text = path.read_text(encoding="utf-8")
    post = frontmatter.loads(text)
    meta = post.metadata
    if not isinstance(meta, dict):
        raise ValueError(f"YAML frontmatter in {path} must parse to a mapping, got {type(meta)}")
    return meta, post.content


def _validate_required_sections(meta: Mapping[str, Any]) -> List[str]:
    missing = sorted(REQUIRED_TOP_LEVEL_SECTIONS - set(meta.keys()))
    errs: List[str] = []
    if missing:
        errs.append(
            "Missing required YAML sections: "
            + ", ".join(missing)
            + ". Required: "
            + ", ".join(sorted(REQUIRED_TOP_LEVEL_SECTIONS))
            + "."
        )
    return errs


def load_dataset(
    dataset_name: str,
    *,
    project_root: Optional[Path] = None,
    validate: bool = True,
    read_only: bool = True,
) -> KnowledgeConfig:
    """
    Load a dataset knowledge file by registry name, parse YAML frontmatter,
    optionally validate against DuckDB, and return KnowledgeConfig.

    Raises:
        KnowledgeValidationError: if validate=True and checks fail.
        FileNotFoundError, KeyError, ValueError: for registry / IO / parse issues.
    """
    root = _find_project_root(project_root)
    registry = _read_registry(root)
    entry = _registry_entry_for_name(registry, dataset_name)
    rel_knowledge = entry.get("knowledge_file")
    if not rel_knowledge:
        raise ValueError(f"Registry entry for {dataset_name!r} has no knowledge_file.")
    knowledge_path = _resolve_path(root, rel_knowledge)

    meta, _ = _load_knowledge_markdown(knowledge_path)
    section_errors = _validate_required_sections(meta)
    if section_errors:
        vr = ValidationResult(ok=False, errors=section_errors)
        raise KnowledgeValidationError(
            "Knowledge file failed structural validation.", vr
        )

    ds = meta.get("dataset")
    if not isinstance(ds, Mapping):
        raise ValueError("'dataset' must be a mapping")
    source = ds.get("source")
    if not isinstance(source, Mapping):
        raise ValueError("dataset.source must be a mapping")
    duckdb_rel = source.get("duckdb")
    table_name = str(source.get("table_name", ""))
    if not duckdb_rel:
        raise ValueError("dataset.source.duckdb is required")
    duckdb_path = str(_resolve_path(root, duckdb_rel))

    config = _build_knowledge_config(
        meta,
        knowledge_file_path=knowledge_path,
        resolved_duckdb=duckdb_path,
        table_name=table_name,
    )

    if not validate:
        return config

    conn = duckdb.connect(config.duckdb_path, read_only=read_only)
    try:
        result = validate_knowledge_file(config, conn)
        if str(ds.get("name", "")) != dataset_name:
            result.warnings.append(
                f"dataset.name in YAML ({ds.get('name')!r}) differs from registry id {dataset_name!r}."
            )
        if not result.ok:
            raise KnowledgeValidationError(
                "Knowledge file failed validation against DuckDB and schema rules.",
                result,
            )
    finally:
        conn.close()

    return config


def load_active_dataset(
    *,
    project_root: Optional[Path] = None,
    validate: bool = True,
    read_only: bool = True,
) -> KnowledgeConfig:
    """Load the dataset marked active in `.agents/datasets/dataset_registry.json`."""
    root = _find_project_root(project_root)
    registry = _read_registry(root)
    name = registry.get("active_dataset")
    if not name:
        raise KeyError("Registry has no active_dataset.")
    return load_dataset(
        str(name), project_root=root, validate=validate, read_only=read_only
    )
