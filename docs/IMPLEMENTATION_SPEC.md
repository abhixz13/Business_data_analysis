# Universal QBR Analytics System - Implementation Specification

**Version**: 1.0  
**Date**: 2026-04-26  
**Status**: Ready for Implementation

---

## Executive Summary

This specification defines a universal, dataset-agnostic analytics pipeline that transforms natural language queries into actionable business insights. The system operates as a black box from the user's perspective: **User Input → System Processing → Structured Output** (Insights + Table + Optional Chart).

### Key Design Decisions

| Decision Area | Choice | Rationale |
|---------------|--------|-----------|
| **Interface** | Jupyter Notebook | Native Cursor integration, persistent results, git-friendly |
| **Data Source** | DuckDB (always) | Supports complex queries, full SQL power |
| **Dataset Selection** | Active state + cell config | Simple `use_dataset()` call, editable |
| **Column Mapping** | Progressive learning with clarifying questions | Flexible, learns from user, session memory |
| **Notebook Structure** | Single universal, save specialized versions | Organic evolution, no premature structure |
| **Knowledge File** | Structured YAML with flexible extensions | Required minimum + dataset-specific additions |
| **Validation** | Strict | Force correctness before execution |
| **Chart Generation** | On explicit request only | Reduce clutter, user controls when needed |
| **Insight Depth** | Light (3-4 bullets) | Quick scan, executive-ready |

---

## System Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                         USER LAYER                              │
│  Jupyter Notebook: notebooks/qbr_analyzer.ipynb                │
│  - Cell 1: Setup (hidden, run once)                            │
│  - Cell 2: Dataset config (use_dataset(...))                   │
│  - Cell 3: Query interface (natural language)                  │
└─────────────────────────────────────────────────────────────────┘
                              ↓
┌─────────────────────────────────────────────────────────────────┐
│                    PROCESSING LAYER                             │
│  Python Module: src/qbr_analyzer/                              │
│  - knowledge_loader.py    → Load & validate knowledge files    │
│  - query_parser.py        → NL → Structured query object       │
│  - duckdb_engine.py       → Execute SQL queries                │
│  - insight_generator.py   → Auto-generate key findings         │
│  - output_formatter.py    → Format tables & charts             │
│  - session_memory.py      → Progressive learning storage       │
└─────────────────────────────────────────────────────────────────┘
                              ↓
┌─────────────────────────────────────────────────────────────────┐
│                      DATA LAYER                                 │
│  - Knowledge Files: .agents/datasets/{name}_knowledge.md       │
│  - DuckDB Cache: cache/{name}.duckdb                           │
│  - Session State: .session/learned_mappings.json               │
└─────────────────────────────────────────────────────────────────┘
                              ↓
┌─────────────────────────────────────────────────────────────────┐
│                      OUTPUT LAYER                               │
│  Structured Display:                                            │
│  1. 📊 Insights (3-4 auto-generated bullets)                   │
│  2. 📋 Data Table (interactive, sortable via itables)          │
│  3. 📈 Chart (conditional - plotly if requested)               │
└─────────────────────────────────────────────────────────────────┘
```

---

## File Structure

```
QBR_analysis/
├── .agents/
│   └── datasets/
│       ├── intersight_bookings_2026-04-24_knowledge.md
│       ├── dataset_registry.json                    # NEW: Active dataset tracker
│       └── {future_dataset}_knowledge.md
│
├── cache/
│   └── intersight_bookings_2026-04-24.duckdb
│
├── src/
│   └── qbr_analyzer/                                # NEW: Core engine
│       ├── __init__.py
│       ├── knowledge_loader.py
│       ├── query_parser.py
│       ├── duckdb_engine.py
│       ├── insight_generator.py
│       ├── output_formatter.py
│       └── session_memory.py
│
├── notebooks/
│   ├── qbr_analyzer.ipynb                           # NEW: Universal notebook
│   └── {saved_specialized}.ipynb                     # User-created specializations
│
├── .session/                                         # NEW: Runtime state
│   └── learned_mappings.json
│
├── outputs/
│   └── Q3FY26_pApp_QBR_20260426T135935.xlsx         # Reference outputs
│
├── docs/
│   ├── IMPLEMENTATION_SPEC.md                       # THIS FILE
│   └── KNOWLEDGE_FILE_TEMPLATE.md                   # NEW: Template for new datasets
│
└── requirements.txt                                  # Updated with new deps
```

---

## Phase 1: Knowledge File System

### 1.1 Knowledge File Schema (YAML-in-Markdown)

**Location**: `.agents/datasets/{dataset_name}_knowledge.md`

**Template Structure**:

```yaml
---
# ==============================================================
# REQUIRED SECTIONS (All datasets must have these)
# ==============================================================

dataset:
  name: intersight_bookings_2026-04-24
  description: Intersight product bookings data for QBR analysis
  version: 1.0
  source:
    duckdb: cache/intersight_bookings_2026-04-24.duckdb
    excel: data/intersight_bookings_2026-04-24.xlsx
    table_name: bookings
  active: true  # Only one dataset can be active at a time

# Column inventory with types and descriptions
columns:
  LEVEL_1_NAME:
    type: categorical
    description: Top-level geography (sales hierarchy)
    sample_values: [EMEA, Americas, APJ]
    nullable: false
  
  SCMS_NAME:
    type: categorical
    description: Customer segment classification
    sample_values: [Enterprise, Commercial, Public Sector]
    nullable: false
  
  FISCAL_QUARTER_ID:
    type: temporal
    description: Fiscal quarter identifier (YYYYQ format)
    sample_values: [20253, 20261, 20263]
    nullable: false
  
  ACTUAL_BOOKINGS:
    type: numeric
    description: Headline bookings metric in USD
    sample_values: [150000, -5000, 2500000]
    nullable: false
    allow_negative: true

# Natural language aliases for columns
aliases:
  # Format: user_term: [target_column, synonym1, synonym2]
  bookings: [ACTUAL_BOOKINGS, revenue, sales, booking]
  geography: [LEVEL_1_NAME, region, geo, area, territory]
  segment: [SCMS_NAME, customer_type, customer_segment, market]
  quarter: [FISCAL_QUARTER_ID, fiscal_quarter, period, qtr]
  customer: [CUSTOMER_NAME, account, client, customer_name]
  partner: [PARTNER_NAME, reseller, distributor, channel]

# Available metrics with aggregation rules
metrics:
  - name: bookings
    column: ACTUAL_BOOKINGS
    aggregation: sum
    format: currency
    description: Total bookings amount
  
  - name: deal_count
    column: ORDER_LINE_NUMBER
    aggregation: count_distinct
    format: integer
    description: Number of unique deals
  
  - name: customer_count
    column: CUSTOMER_NAME
    aggregation: count_distinct
    format: integer
    description: Number of unique customers

# Time dimension configuration
time:
  primary_column: FISCAL_QUARTER_ID
  display_column: SHORT_QUARTER_NAME
  full_label_column: QUARTER
  type: fiscal_quarter
  fiscal_year_start_month: 8  # Cisco fiscal year starts in August
  
  # Time comparison support
  comparisons:
    - type: yoy
      label: Year over Year
      formula: current - prior_year
    - type: qoq
      label: Quarter over Quarter
      formula: current - prior_quarter

# Dimensions for grouping and filtering
dimensions:
  geography:
    column: LEVEL_1_NAME
    type: categorical
    hierarchy: [LEVEL_1_NAME, LEVEL_2_NAME, LEVEL_3_NAME]
    description: Sales territory hierarchy
  
  segment:
    column: SCMS_NAME
    type: categorical
    description: Market segment classification
  
  product:
    column: IntersightConsumption
    type: categorical
    filter_presets:
      pApp: "IntersightConsumption = 'pApp'"
      SaaS: "IntersightConsumption = 'SaaS'"
      All: "IntersightConsumption IS NOT NULL"

# ==============================================================
# OPTIONAL SECTIONS (Dataset-specific extensions)
# ==============================================================

# Data quality rules
data_quality:
  sentinel_values:
    ORDER_LINE_NUMBER: -6666  # Treat as null
    CONTRACT_NUMBER: -999.000000  # Treat as null
  
  negative_handling:
    ACTUAL_BOOKINGS: keep  # Keep negative values (reversals/credits)
  
  null_handling:
    CUSTOMER_NAME: warn  # Warn if nulls found, don't fail

# Derived metric formulas
derived_metrics:
  yoy_growth_pct:
    formula: "((current - prior) / ABS(prior)) * 100"
    format: percentage
    null_handling: "return null if prior == 0"
  
  yoy_delta:
    formula: "current - prior"
    format: currency
  
  concentration_pct:
    formula: "(value / total) * 100"
    format: percentage

# Business rules for insight generation
business_rules:
  primary_metric: ACTUAL_BOOKINGS
  key_dimensions: [LEVEL_1_NAME, SCMS_NAME]
  significance_threshold: 20  # ±20% YoY is significant
  
  insight_priorities:
    - largest_value
    - highest_growth
    - largest_decline
    - significant_changes
    - concentration

# Dataset-specific extensions (fully flexible)
extensions:
  product_taxonomy:
    pApp: "Private Appliance"
    SaaS: "Software as a Service"
  
  fiscal_calendar:
    fy26_q3: [20263, "Q3 '26"]
    fy26_q2: [20262, "Q2 '26"]
---
```

### 1.2 Dataset Registry

**New File**: `.agents/datasets/dataset_registry.json`

```json
{
  "active_dataset": "intersight_bookings_2026-04-24",
  "datasets": [
    {
      "name": "intersight_bookings_2026-04-24",
      "knowledge_file": ".agents/datasets/intersight_bookings_2026-04-24_knowledge.md",
      "status": "active",
      "last_used": "2026-04-26T18:00:00Z"
    }
  ]
}
```

### 1.3 Knowledge File Validator

**Purpose**: Strict validation before execution

**Validation Checks**:
1. Required sections present (dataset, columns, aliases, metrics, time, dimensions)
2. Column names exist in DuckDB table
3. Metric aggregation functions valid (sum, avg, count, count_distinct, min, max)
4. Time column types match (temporal columns must be date/timestamp/integer)
5. No duplicate aliases
6. Filter preset SQL syntax valid

**Error Behavior**: Block execution, provide detailed error message with fix guidance

---

## Phase 2: Core Processing Engine

### 2.1 Module: `knowledge_loader.py`

**Responsibilities**:
- Load knowledge file from markdown
- Parse YAML frontmatter
- Validate structure
- Connect to DuckDB and verify columns
- Return `KnowledgeConfig` object

**Key Classes**:

```python
@dataclass
class KnowledgeConfig:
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
```

**Key Functions**:

```python
def load_active_dataset() -> KnowledgeConfig:
    """Load the currently active dataset configuration"""
    
def load_dataset(dataset_name: str) -> KnowledgeConfig:
    """Load specific dataset by name"""
    
def validate_knowledge_file(config: KnowledgeConfig, conn: duckdb.DuckDBPyConnection) -> ValidationResult:
    """Validate knowledge file against actual DuckDB schema"""
```

---

### 2.2 Module: `query_parser.py`

**Responsibilities**:
- Parse natural language query
- Map user terms to columns using aliases
- Ask clarifying questions for unmapped terms
- Build structured query object
- Store learned mappings in session

**Key Classes**:

```python
@dataclass
class QueryIntent:
    dimensions: List[str]  # Columns to group by
    metrics: List[str]  # Metrics to calculate
    filters: Dict[str, Any]  # WHERE clause conditions
    time_period: Optional[str]  # Time filter
    time_comparison: Optional[str]  # yoy, qoq, trend
    aggregation: str  # sum, avg, count
    chart_requested: bool  # True if chart keywords detected
    chart_type: Optional[str]  # bar, line, heatmap
    raw_query: str  # Original user query
```

**Key Functions**:

```python
def parse_query(query: str, config: KnowledgeConfig, session: SessionMemory) -> QueryIntent:
    """Parse natural language into structured intent"""
    
def map_term_to_column(term: str, config: KnowledgeConfig, session: SessionMemory) -> Optional[str]:
    """Map user term to column name, ask for clarification if needed"""
    
def detect_chart_request(query: str) -> Tuple[bool, Optional[str]]:
    """Detect if user wants a chart and what type"""
```

**Clarifying Question Flow**:

```python
# Example interaction
user_query = "Show me bookings by territory for Q3"

# System checks aliases
"bookings" → Found: ACTUAL_BOOKINGS
"Q3" → Found: Quarter filter
"territory" → NOT FOUND

# System asks
print("❓ I don't recognize 'territory'. Did you mean:")
print("  1. geography (LEVEL_1_NAME)")
print("  2. segment (SCMS_NAME)")
print("  3. country (COUNTRY)")
print("  4. Something else")

user_response = "1"  # User selects geography

# System learns
session.learn_mapping("territory", "LEVEL_1_NAME")

# Continue processing with LEVEL_1_NAME
```

---

### 2.3 Module: `duckdb_engine.py`

**Responsibilities**:
- Connect to DuckDB
- Build SQL from QueryIntent
- Execute query
- Calculate derived metrics (YoY, growth %)
- Return pandas DataFrame

**Key Functions**:

```python
def build_sql(intent: QueryIntent, config: KnowledgeConfig) -> str:
    """Generate SQL query from intent object"""
    
def execute_query(sql: str, duckdb_path: str) -> pd.DataFrame:
    """Execute SQL and return DataFrame"""
    
def calculate_yoy(df: pd.DataFrame, config: KnowledgeConfig) -> pd.DataFrame:
    """Calculate year-over-year comparisons"""
    
def calculate_derived_metrics(df: pd.DataFrame, config: KnowledgeConfig) -> pd.DataFrame:
    """Add all derived metrics from knowledge file"""
```

**SQL Generation Strategy**:

```python
# Example: "Show me pApp bookings by geography for Q3 FY26 with YoY"

# Step 1: Base query
SELECT
  LEVEL_1_NAME as geography,
  FISCAL_QUARTER_ID,
  SHORT_QUARTER_NAME,
  SUM(ACTUAL_BOOKINGS) as bookings
FROM bookings
WHERE IntersightConsumption = 'pApp'
  AND FISCAL_QUARTER_ID IN (20253, 20263)  # Q3 FY25 and Q3 FY26 for YoY
GROUP BY LEVEL_1_NAME, FISCAL_QUARTER_ID, SHORT_QUARTER_NAME

# Step 2: Pivot for YoY (done in pandas after query)
# Step 3: Calculate YoY % and delta
```

---

### 2.4 Module: `insight_generator.py`

**Responsibilities**:
- Auto-detect key patterns in data
- Generate 3-4 bullet point insights
- Format with icons and specific numbers
- Prioritize by business rules

**Key Functions**:

```python
def generate_insights(df: pd.DataFrame, config: KnowledgeConfig, intent: QueryIntent) -> List[str]:
    """Auto-generate 3-4 key insights from results"""
    
def detect_top_performer(df: pd.DataFrame, metric: str) -> str:
    """Find largest value"""
    
def detect_best_growth(df: pd.DataFrame) -> str:
    """Find highest YoY growth"""
    
def detect_largest_decline(df: pd.DataFrame) -> str:
    """Find largest YoY decline"""
    
def detect_significant_changes(df: pd.DataFrame, threshold: float) -> str:
    """Count significant changes"""
```

**Insight Template Examples**:

```python
insights = [
    "🌍 EMEA leads with ${value:,.0f} in Q3 FY26",
    "📈 Americas grew +{pct:.1f}% YoY, strongest growth",
    "📉 APJ declined -{pct:.1f}% YoY, driven by Commercial segment",
    "⚠️ {count} geography-segment combinations show significant change (±20%)"
]
```

---

### 2.5 Module: `output_formatter.py`

**Responsibilities**:
- Format DataFrame for display
- Apply currency/percentage formatting
- Generate charts if requested
- Return structured output object

**Key Functions**:

```python
def format_table(df: pd.DataFrame, config: KnowledgeConfig) -> HTML:
    """Format DataFrame with proper styling using itables"""
    
def generate_chart(df: pd.DataFrame, intent: QueryIntent, config: KnowledgeConfig) -> Optional[plotly.Figure]:
    """Generate interactive plotly chart"""
    
def apply_formatting(df: pd.DataFrame, column: str, format_type: str) -> pd.Series:
    """Apply currency/percentage/integer formatting"""
```

**Chart Auto-Selection Logic**:

```python
def select_chart_type(df: pd.DataFrame, intent: QueryIntent) -> str:
    """Auto-select best chart type based on data shape"""
    
    num_dimensions = len(intent.dimensions)
    num_metrics = len(intent.metrics)
    has_time = intent.time_period is not None
    
    if has_time and num_metrics == 1:
        return "line"  # Time series
    elif num_dimensions == 1 and num_metrics == 1:
        return "bar"  # Single dimension
    elif num_dimensions == 2 and num_metrics == 1:
        return "heatmap"  # Two dimensions
    elif num_metrics > 1:
        return "grouped_bar"  # Multiple metrics
    else:
        return "bar"  # Default
```

---

### 2.6 Module: `session_memory.py`

**Responsibilities**:
- Store learned term mappings within session
- Persist to `.session/learned_mappings.json`
- Load on notebook restart

**Key Classes**:

```python
@dataclass
class SessionMemory:
    dataset_name: str
    learned_mappings: Dict[str, str]  # user_term -> column_name
    session_id: str
    timestamp: str
```

**Key Functions**:

```python
def learn_mapping(user_term: str, column_name: str):
    """Store learned mapping"""
    
def get_mapping(user_term: str) -> Optional[str]:
    """Retrieve learned mapping"""
    
def save_session():
    """Persist to disk"""
    
def load_session(session_id: str) -> SessionMemory:
    """Load from disk"""
```

---

## Phase 3: Jupyter Notebook Interface

### 3.1 Notebook Structure: `qbr_analyzer.ipynb`

**Cell 1: Setup (Hidden, Run Once)**

```python
# =============================================================================
# QBR ANALYZER - UNIVERSAL ANALYTICS ENGINE
# =============================================================================
# DO NOT EDIT THIS CELL
# Run once at notebook start

import sys
sys.path.append('../src')

from qbr_analyzer import (
    load_active_dataset,
    parse_query,
    execute_analysis,
    display_results,
    SessionMemory
)

import warnings
warnings.filterwarnings('ignore')

# Initialize session
session = SessionMemory.create_new()

print("✅ QBR Analyzer loaded successfully")
print(f"📊 Session ID: {session.session_id}")
```

**Cell 2: Dataset Configuration**

```python
# =============================================================================
# DATASET SELECTION
# =============================================================================
# The active dataset is automatically loaded.
# To switch datasets, edit the dataset name below:

use_dataset("intersight_bookings_2026-04-24")

# This will:
# - Load knowledge file
# - Validate structure
# - Connect to DuckDB
# - Display dataset summary

# Output:
# ✅ Dataset: intersight_bookings_2026-04-24
# 📊 Rows: 455,994
# 📋 Columns: 125
# 🔑 Primary Metric: ACTUAL_BOOKINGS
# 📅 Time Range: Q3 FY25 - Q3 FY26
```

**Cell 3: Query Interface (USER EDITS HERE)**

```python
# =============================================================================
# QUERY INTERFACE
# =============================================================================
# Enter your question in natural language below:

query = """
Show me pApp bookings by geography for Q3 FY26 with YoY comparison
"""

# Run analysis
run_analysis(query)

# Output will appear below automatically:
# 1. Insights (3-4 bullets)
# 2. Data Table (interactive)
# 3. Chart (if requested)
```

**Cell 4: Additional Query (Repeatable)**

```python
# Run another query without re-running setup

query = """
Which customers drove EMEA Enterprise segment growth?
"""

run_analysis(query)
```

---

### 3.2 Core Function: `run_analysis()`

**Signature**:

```python
def run_analysis(query: str) -> None:
    """
    Execute complete analysis pipeline and display results.
    
    This is the main user-facing function that orchestrates:
    1. Load knowledge config
    2. Parse query intent
    3. Execute DuckDB query
    4. Generate insights
    5. Format and display output
    
    Args:
        query: Natural language query string
        
    Output:
        Displays structured output in notebook:
        - Insights section
        - Interactive table
        - Chart (if requested)
    """
```

**Implementation Flow**:

```python
def run_analysis(query: str) -> None:
    global session
    
    # 1. Load configuration
    config = load_active_dataset()
    
    # 2. Parse query
    intent = parse_query(query, config, session)
    
    # 3. Handle clarifying questions if needed
    if intent.requires_clarification:
        # Display question, wait for input, learn mapping
        term = intent.unclear_terms[0]
        answer = ask_clarification(term, config)
        session.learn_mapping(term, answer)
        # Re-parse with learned mapping
        intent = parse_query(query, config, session)
    
    # 4. Execute query
    df = execute_query(intent, config)
    
    # 5. Generate insights
    insights = generate_insights(df, config, intent)
    
    # 6. Format output
    formatted_table = format_table(df, config)
    chart = generate_chart(df, intent, config) if intent.chart_requested else None
    
    # 7. Display
    display_results(insights, formatted_table, chart)
```

---

## Phase 4: Output Display System

### 4.1 Output Structure (Consistent for All Queries)

```
┌─────────────────────────────────────────────────────────────────┐
│ ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━ │
│ 📊 KEY INSIGHTS                                                 │
│ ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━ │
│                                                                 │
│ • 🌍 EMEA leads with $2,345,678 in Q3 FY26                    │
│ • 📈 Americas grew +45.2% YoY, strongest growth                │
│ • 📉 APJ declined -12.3% YoY, driven by Commercial segment     │
│ • ⚠️ 3 geography-segment combinations show significant change  │
│                                                                 │
│ ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━ │
│ 📋 DATA TABLE                                                   │
│ ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━ │
│                                                                 │
│ [Interactive sortable table rendered by itables]               │
│ - Pagination enabled                                            │
│ - Search box visible                                            │
│ - Currency/percentage formatting applied                        │
│ - Color coding: green (growth), red (decline)                  │
│                                                                 │
│ ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━ │
│ 📈 CHART (if requested)                                        │
│ ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━ │
│                                                                 │
│ [Interactive plotly chart]                                      │
│ - Hover tooltips with exact values                             │
│ - Zoom and pan enabled                                          │
│ - Download as PNG option                                        │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

### 4.2 Display Function Implementation

```python
def display_results(insights: List[str], table: HTML, chart: Optional[plotly.Figure]) -> None:
    """Display structured output in notebook"""
    
    from IPython.display import display, HTML, Markdown
    
    # Section 1: Insights
    display(HTML("<hr><h2>📊 KEY INSIGHTS</h2><hr>"))
    for insight in insights:
        display(Markdown(f"**{insight}**"))
    
    # Section 2: Table
    display(HTML("<br><hr><h2>📋 DATA TABLE</h2><hr>"))
    display(table)
    
    # Section 3: Chart (conditional)
    if chart is not None:
        display(HTML("<br><hr><h2>📈 CHART</h2><hr>"))
        chart.show()
```

---

## Phase 5: Installation & Setup

### 5.1 Python Dependencies

**Update `requirements.txt`**:

```txt
# Existing dependencies
duckdb==1.5.2
pandas==3.0.2
openpyxl==3.1.5
jupyter==1.1.1
ipywidgets==8.1.8
PyYAML==6.0.3

# NEW: Add these
plotly==5.20.0          # Interactive charts
itables==2.0.0          # Interactive tables in Jupyter
python-frontmatter==1.1.0  # Parse YAML frontmatter from markdown
```

**Installation Command**:

```bash
cd /Users/abhijeetsinghx2/Documents/Appliance\ QBR/QBR_analysis
source .venv/bin/activate
pip install plotly itables python-frontmatter
```

### 5.2 Initial Setup Script

**Create**: `scripts/setup_analyzer.py`

```python
"""
One-time setup script for QBR Analyzer
Initializes directories, registry, and session storage
"""

import json
import os
from pathlib import Path

def setup():
    base_path = Path("/Users/abhijeetsinghx2/Documents/Appliance QBR/QBR_analysis")
    
    # Create directories
    (base_path / ".session").mkdir(exist_ok=True)
    (base_path / "notebooks").mkdir(exist_ok=True)
    (base_path / "src" / "qbr_analyzer").mkdir(parents=True, exist_ok=True)
    (base_path / "docs").mkdir(exist_ok=True)
    
    # Create dataset registry if not exists
    registry_path = base_path / ".agents" / "datasets" / "dataset_registry.json"
    if not registry_path.exists():
        registry = {
            "active_dataset": "intersight_bookings_2026-04-24",
            "datasets": [
                {
                    "name": "intersight_bookings_2026-04-24",
                    "knowledge_file": ".agents/datasets/intersight_bookings_2026-04-24_knowledge.md",
                    "status": "active",
                    "last_used": None
                }
            ]
        }
        registry_path.write_text(json.dumps(registry, indent=2))
    
    print("✅ Setup complete")
    print(f"📁 Created .session/ for session state")
    print(f"📁 Created notebooks/ for user notebooks")
    print(f"📁 Created src/qbr_analyzer/ for engine code")
    print(f"📄 Created dataset_registry.json")

if __name__ == "__main__":
    setup()
```

---

## Phase 6: Implementation Sequence

### Week 1: Core Infrastructure

**Day 1-2**: Knowledge File System
- [ ] Create knowledge file template (KNOWLEDGE_FILE_TEMPLATE.md)
- [ ] Convert existing intersight_bookings knowledge to new YAML schema
- [ ] Implement `knowledge_loader.py` with validation
- [ ] Create dataset registry system
- [ ] Test: Load and validate intersight_bookings knowledge file

**Day 3-4**: Query Parser
- [ ] Implement `query_parser.py` basic NL parsing
- [ ] Build alias mapping system
- [ ] Implement clarifying question flow
- [ ] Create `session_memory.py` for learned mappings
- [ ] Test: Parse 10 example queries, handle unmapped terms

**Day 5**: DuckDB Engine
- [ ] Implement `duckdb_engine.py` SQL generation
- [ ] Build query execution pipeline
- [ ] Add YoY calculation logic
- [ ] Test: Generate and execute SQL for parsed queries

### Week 2: Output & Interface

**Day 6**: Insight Generator
- [ ] Implement `insight_generator.py` pattern detection
- [ ] Build insight templates
- [ ] Add prioritization logic
- [ ] Test: Generate insights for sample DataFrames

**Day 7-8**: Output Formatter
- [ ] Implement `output_formatter.py` table formatting
- [ ] Build chart generation with plotly
- [ ] Add auto chart-type selection
- [ ] Integrate itables for interactive tables
- [ ] Test: Format and display all output types

**Day 9-10**: Jupyter Notebook
- [ ] Create `qbr_analyzer.ipynb` with all cells
- [ ] Build `run_analysis()` orchestration function
- [ ] Add error handling and user feedback
- [ ] Test: Run end-to-end with intersight_bookings dataset

### Week 3: Testing & Documentation

**Day 11-12**: Integration Testing
- [ ] Test 20+ diverse queries
- [ ] Test clarifying question flow
- [ ] Test session persistence
- [ ] Test error cases (invalid knowledge file, bad SQL)
- [ ] Test chart generation for different data shapes

**Day 13-14**: Documentation
- [ ] Write user guide (how to use the notebook)
- [ ] Write knowledge file creation guide
- [ ] Document common query patterns
- [ ] Create troubleshooting guide

**Day 15**: Polish & Release
- [ ] Add logging for debugging
- [ ] Optimize query performance
- [ ] Add helpful error messages
- [ ] Final end-to-end test

---

## Phase 7: Testing Plan

### 7.1 Unit Tests

**Test Suite 1: Knowledge Loader**
```python
def test_load_valid_knowledge_file():
    """Should load and parse valid knowledge file"""
    
def test_reject_missing_required_section():
    """Should fail if required section missing"""
    
def test_validate_column_names_exist():
    """Should fail if column not in DuckDB table"""
```

**Test Suite 2: Query Parser**
```python
def test_parse_simple_query():
    """Parse 'Show me bookings by geography'"""
    
def test_detect_chart_request():
    """Detect 'with a chart' in query"""
    
def test_map_aliases():
    """Map 'revenue' to ACTUAL_BOOKINGS"""
    
def test_handle_unmapped_term():
    """Trigger clarifying question for unknown term"""
```

**Test Suite 3: DuckDB Engine**
```python
def test_build_simple_sql():
    """Generate SQL for basic aggregation"""
    
def test_build_yoy_comparison():
    """Generate SQL for YoY query"""
    
def test_execute_query():
    """Execute SQL and return DataFrame"""
```

### 7.2 Integration Tests

**End-to-End Query Tests**:

```python
test_queries = [
    # Basic aggregation
    "Show me pApp bookings by geography for Q3 FY26",
    
    # YoY comparison
    "Compare Q3 FY26 vs Q3 FY25 bookings by segment",
    
    # Drill-down
    "Which customers drove EMEA Enterprise segment growth?",
    
    # Chart request
    "Show me quarterly booking trends with a line chart",
    
    # Multiple dimensions
    "Bookings by geography and segment for Q3 FY26",
    
    # Filter with unmapped term
    "Show me revenue by territory"  # Should ask: "territory" = ?
]

for query in test_queries:
    result = run_analysis(query)
    assert result.insights is not None
    assert result.table is not None
    # Validate output structure
```

### 7.3 Performance Benchmarks

**Target Performance**:
- Knowledge file load + validation: < 1 second
- Query parsing: < 500ms
- DuckDB query execution: < 3 seconds (for 455K rows)
- Insight generation: < 200ms
- Total end-to-end: < 5 seconds

---

## Phase 8: User Workflows

### Workflow 1: First-Time User

```
1. User receives QBR_analysis repository
2. User runs: source .venv/bin/activate
3. User opens: notebooks/qbr_analyzer.ipynb
4. User runs Cell 1 (setup) - one time only
5. User sees active dataset: intersight_bookings_2026-04-26
6. User types query in Cell 3: "Show me pApp bookings by geography for Q3"
7. User runs cell
8. System displays: Insights + Table
9. User types another query in new cell
10. Repeat
```

### Workflow 2: Adding New Dataset

```
1. User receives new dataset: sales_pipeline.xlsx
2. User converts to DuckDB (existing script)
3. User creates: sales_pipeline_2026_04_knowledge.md
   - Copies KNOWLEDGE_FILE_TEMPLATE.md
   - Fills in columns, aliases, metrics, dimensions
4. User runs validation: python scripts/validate_knowledge.py
5. System validates and reports issues
6. User fixes issues, re-validates until pass
7. User updates dataset_registry.json to set new dataset as active
8. User opens qbr_analyzer.ipynb
9. User runs: use_dataset("sales_pipeline_2026_04")
10. System loads new dataset
11. User queries new dataset with same notebook
```

### Workflow 3: Saving Specialized Notebook

```
1. User runs 5 queries for Q3 QBR in qbr_analyzer.ipynb
2. User satisfied with results
3. User: File → Save As → "intersight_q3_fy26_qbr.ipynb"
4. Next quarter:
   - User opens intersight_q3_fy26_qbr.ipynb
   - User updates quarter filters in queries (Q3 → Q4)
   - User runs all cells
   - New Q4 results appear
5. User saves as "intersight_q4_fy26_qbr.ipynb"
```

---

## Phase 9: Extension Points

### 9.1 Future Enhancements

**Priority 1: Multi-Dataset Comparison**
- Allow queries across datasets
- Example: "Compare Intersight bookings vs Sales pipeline revenue"

**Priority 2: Scheduled Reports**
- Auto-run queries on schedule
- Email results as PDF/HTML

**Priority 3: Custom Insight Rules**
- User-defined insight templates in knowledge file
- Business-specific pattern detection

**Priority 4: Export to PowerPoint**
- One-click export to QBR deck format
- Template-driven slide generation

**Priority 5: Query History & Favorites**
- Save frequently used queries
- Quick access to past results

### 9.2 Knowledge File Extensions

Future datasets can add custom sections:

```yaml
extensions:
  # Support case specific
  sla_definitions:
    P1: 4 hours
    P2: 24 hours
  
  # Sales pipeline specific
  stage_funnel:
    order: [Prospecting, Qualification, Proposal, Won]
    conversion_rates: {...}
  
  # Web analytics specific
  event_taxonomy:
    pageview: {...}
    click: {...}
```

---

## Phase 10: Success Criteria

### Functional Success
- [ ] User can query any dataset with natural language
- [ ] System asks clarifying questions for unmapped terms
- [ ] System learns mappings and remembers within session
- [ ] Output always has 3 sections: Insights, Table, Chart (if requested)
- [ ] Tables are interactive (sort, search, paginate)
- [ ] Charts are interactive (hover, zoom)
- [ ] Knowledge file validation catches errors before execution
- [ ] User can switch datasets with single line of code
- [ ] User can save specialized notebooks organically

### Performance Success
- [ ] End-to-end query < 5 seconds
- [ ] Knowledge file load < 1 second
- [ ] No memory leaks on repeated queries

### Usability Success
- [ ] Non-technical PM can use without training
- [ ] Error messages are clear and actionable
- [ ] Setup takes < 5 minutes
- [ ] Adding new dataset takes < 1 hour

---

## Appendices

### Appendix A: Example Queries

**Simple Aggregation**:
```
"Show me pApp bookings for Q3 FY26"
"What are total bookings by geography?"
"Count unique customers in EMEA"
```

**YoY Comparison**:
```
"Compare Q3 FY26 vs Q3 FY25 bookings"
"Show YoY growth by segment"
"Which geography grew the most?"
```

**Drill-Down**:
```
"Top customers in EMEA Enterprise segment"
"Which partners drove Americas growth?"
"Show customer concentration in APJ"
```

**Trend Analysis**:
```
"Quarterly booking trends for last 5 quarters"
"Show monthly progression in Q3"
"Week over week bookings"
```

**Multi-Dimensional**:
```
"Bookings by geography and segment"
"Product mix by partner tier"
"Segment performance across all geographies"
```

**Chart Requests**:
```
"Show me quarterly trends with a line chart"
"Bookings by geography with a bar chart"
"Geography vs segment heatmap"
```

### Appendix B: Knowledge File Checklist

When creating a new knowledge file, ensure:

- [ ] `dataset` section complete with paths
- [ ] All key columns documented in `columns`
- [ ] At least 5 aliases defined for common terms
- [ ] At least 1 metric with aggregation rule
- [ ] Time configuration with primary column
- [ ] At least 2 dimensions defined
- [ ] Sample values provided for categorical columns
- [ ] Null handling rules specified
- [ ] Data quality rules defined if needed
- [ ] File validated with validation script

### Appendix C: Troubleshooting Guide

**Issue: "Column not found in DuckDB table"**
- Check knowledge file column names match DuckDB schema exactly
- Run: `SELECT * FROM table_name LIMIT 1` to verify

**Issue: "Clarifying question appears every time"**
- Session memory not persisting
- Check `.session/learned_mappings.json` exists and is writable

**Issue: "Query returns no results"**
- Check filter values match data exactly (case-sensitive)
- Run SQL directly in DuckDB to debug

**Issue: "Chart not appearing"**
- Chart only shows if explicitly requested
- Add "with a chart" or "show me a graph" to query

**Issue: "Table formatting broken"**
- Ensure itables installed: `pip list | grep itables`
- Clear notebook output and re-run

---

## Document Change Log

| Version | Date | Author | Changes |
|---------|------|--------|---------|
| 1.0 | 2026-04-26 | System | Initial specification created |

---

**END OF IMPLEMENTATION SPECIFICATION**
