# Autonomous QBR Analysis System

An autonomous multi-agent system for natural language business intelligence queries powered by Cursor Agents. Query your data conversationally and get interactive results with citations.

## Overview

This system uses 4 specialized Cursor Agents to transform natural language questions into SQL queries, execute them, generate insights with citations, present results in an interactive Jupyter notebook, and verify output quality. No manual SQL writing required.

**Key Innovation**: Dataset-specific knowledge lives in declarative **adapter files**, not in code. Agents read the adapter to understand schema mappings, insight patterns, and business rules. This makes the system extensible to any dataset - just create a new adapter.

**Recent Enhancement (2026-04-27)**: Added Agent 4 (Verifier) for automated quality checks and chart improvement feedback loops. See `docs/phase0_verifier_integration_20260427.md` for details.

**Example Query**: "Show me pApp bookings by geography for Q3 FY26"  
**Result**: Automatic SQL generation, execution, insights with data citations, interactive notebook output with quality-verified charts

## Quick Start

### Prerequisites

- Python 3.11+
- Cursor IDE
- DuckDB cache of your dataset (see [Data Setup](#data-setup))

### Installation

1. Install required Python packages:
```bash
python3 -m pip install --break-system-packages duckdb pandas nbformat itables plotly openpyxl
```

2. Verify active dataset:
```bash
# Check which dataset is active
grep "active: true" .agents/datasets/*_knowledge.md
# Output: .agents/datasets/intersight_bookings_2026-04-27_knowledge.md:active: true

# If needed, switch to a different dataset
python3 scripts/set_active_dataset.py 2026-04-24
# Output: ✅ Set intersight_bookings_2026-04-24_knowledge.md as active dataset
```

3. Build DuckDB cache (if using new Excel data):
```bash
python3 scripts/build_duckdb_cache.py data/intersight_bookings_2026-04-27.xlsx
# Output:
#   📂 Loading Excel file: data/intersight_bookings_2026-04-27.xlsx
#   ✅ Loaded 455,994 rows
#   💾 Creating DuckDB cache: cache/intersight_bookings_2026-04-27.duckdb
#   ✅ Cache created successfully
```

### Running Your First Query

```bash
# 1. Generate orchestration prompt
python3 scripts/qbr_runner.py "Show me pApp bookings by geography for Q3 FY26"
# Output:
#   ======================================================================
#   QBR Analysis Workspace Ready
#   ======================================================================
#   Run ID:    RUN_20260427T180000_abc123
#   Workspace: .agents/runtime/runs/RUN_20260427T180000_abc123
#
#   Next step: In Cursor Agent chat, reference:
#     @.agents/runtime/runs/RUN_20260427T180000_abc123/_orchestration_prompt.md
#   ======================================================================

# 2. In Cursor Agent chat, paste exactly as shown above:
@.agents/runtime/runs/RUN_20260427T180000_abc123/_orchestration_prompt.md
```

Results appear in:
- Interactive notebook: `notebooks/qbr_interactive_session.ipynb` (query-aware pivots & charts)
- Chat summary with insights and table

### Example Session

```bash
# Query 1: Simple aggregate
python3 scripts/qbr_runner.py "Show me Q3 bookings by geography"
# Then reference the generated prompt in Cursor Agent chat

# Query 2: Conversational drill-down (uses session memory)
python3 scripts/qbr_runner.py "Now drill into Americas"
# Then reference the new prompt in Cursor Agent chat
```

## System Architecture

### Dataset Adapter Pattern

**Core Principle**: Dataset-specific logic lives in declarative adapter files, not in code.

```
Knowledge File (Adapter)          Generic SKILL Files
     ↓                                   ↓
"geography = LEVEL_1_NAME"      "Generate insights using
"bookings = ACTUAL_BOOKINGS"     the adapter's patterns"
"top performer pattern..."              ↓
     ↓                            LLM Agent reads both
     +--------→ LLM Agent ←----------+
                    ↓
           Generates dataset-specific
           Python code on-demand
```

**Benefits:**
- New dataset = new knowledge file (adapter)
- Zero code changes needed
- LLM reasoning preserved (not hardcoded logic)

### 4-Agent Workflow (as of 2026-04-27)

```
User Query
    ↓
┌─────────────────────────────────────────────┐
│  scripts/qbr_runner.py                      │
│  - Creates run workspace                    │
│  - Loads session state                      │
│  - Generates orchestration prompt           │
└─────────────────────────────────────────────┘
    ↓
┌─────────────────────────────────────────────┐
│  Agent 1: Query Planner                     │
│  - LLM-based query understanding            │
│  - Maps business terms to columns           │
│  - Generates SQL with row count prediction  │
│  - Auto-applies LIMIT if >1000 rows         │
│  Output: 01_query_plan.json                 │
└─────────────────────────────────────────────┘
    ↓
┌─────────────────────────────────────────────┐
│  Agent 2: SQL Analyst                       │
│  - Executes SQL (DuckDB)                    │
│  - Enforces hard 1000-row safety threshold  │
│  - Calculates derived metrics (YoY, etc.)   │
│  - Generates insights with citations        │
│  Output: 02_data.json + 02_insights.json    │
└─────────────────────────────────────────────┘
    ↓
┌─────────────────────────────────────────────┐
│  Agent 3: Result Presenter                  │
│  - Analyzes query structure (dimensions,    │
│    comparison type) from 01_query_plan.json │
│  - Applies chart strategy patterns:         │
│    * Hierarchy (≥2 dims) → sunburst/treemap │
│    * Numeric pivots → px.imshow heatmap     │
│    * Long labels → truncate + hover detail  │
│    * Sizing → height = max(500, 40×count)   │
│  - Creates query-aware notebook cells:      │
│    * Interactive charts with Plotly         │
│    * Pivot tables matching query intent     │
│  - Uses absolute paths & pd.read_json()     │
│    to handle null → NaN properly            │
│  Output: Updated notebook + 03_presentation │
└─────────────────────────────────────────────┘
    ↓
┌─────────────────────────────────────────────┐
│  Agent 4: Result Verifier (Phase 0+)        │
│  - Runs jupyter nbconvert --execute         │
│  - Reconciles insights citations with data  │
│  - Validates required artifacts/metadata    │
│  - Checks chart quality heuristics          │
│  - On FAIL: triggers Presenter retry (max 2)│
│  - On WARN: appends notes to chat summary   │
│  Output: 04_verification.json               │
└─────────────────────────────────────────────┘
    ↓
Results in Jupyter Notebook + Chat Summary
```

**Verifier Integration (Added 2026-04-27)**:
- Phase 0: One-time Presenter SKILL enhancement with 4 chart patterns
- Phase 1+: Automated feedback loop with retry capability
- See `docs/phase0_verifier_integration_20260427.md` for details

### Key Features

**1. LLM-Based Query Understanding**
- No regex or deterministic parsing
- Understands business terms: "pApp", "geography", "Q3 FY26", "with YoY"
- Detects conversational refinement: "now drill into X", "compare with Y"

**2. Row Count Safety**
- Planner predicts output rows and auto-applies LIMIT if >1000
- Analyst enforces hard threshold: raises error if >1000 rows
- Prevents agent context overflow with large datasets

**3. Citation Discipline**
- Every insight includes explicit citations
- No floating numbers - all claims tied to reproducible SQL filters
- Example: "EMEA leads with $1.7M" includes filter `LEVEL_1_NAME='EMEA' AND FISCAL_QUARTER_ID=20263`

**4. Query-Aware Presentation**
- Analyzes query structure (dimensions, comparison type) to determine layout
- Generates nested pivot tables for multi-dimensional queries
- Creates comparison tables for YoY queries
- Charts adapt to dimension hierarchy (geography → segment)
- Handles null values properly (JSON null → Pandas NaN)
- Uses absolute paths for notebook portability

**5. Conversational Memory**
- Session state tracks recent queries
- Supports refinement: "drill into EMEA", "now show by segment"
- Inherits filters and dimensions from previous queries

## Directory Structure

```
QBR_analysis/
├── .agents/
│   ├── runtime/
│   │   ├── session.json                    # Query history, learned mappings
│   │   └── runs/                           # Per-query workspaces
│   │       └── RUN_<timestamp>_<hash>/
│   │           ├── 00_request.md           # Original query
│   │           ├── 01_query_plan.json      # Planner output
│   │           ├── 02_data.json            # Query results
│   │           ├── 02_insights.json        # Insights with citations
│   │           └── 03_presentation.json    # Presentation metadata
│   ├── skills/
│   │   ├── qbr-query-planner/SKILL.md      # Agent 1 instructions
│   │   ├── qbr-sql-analyst/SKILL.md        # Agent 2 instructions
│   │   └── qbr-result-presenter/SKILL.md   # Agent 3 instructions
│   ├── datasets/
│   │   └── intersight_bookings_*.md        # Knowledge file (schema, rules)
│   ├── AGENTS.md                           # System operating contract
│   ├── IMPLEMENTATION_STATUS.md            # Task completion log
│   ├── PHASE1_COMPLETE.md                  # Implementation summary
│   └── README.md                           # .agents/ workspace overview
├── lib/
│   └── qbr_helpers/                        # Opt-in utility modules
│       ├── duckdb_utils.py
│       ├── artifact_io.py
│       ├── session_state.py
│       └── notebook_manager.py
├── scripts/
│   ├── qbr_runner.py                       # CLI entry point
│   ├── build_duckdb_cache.py               # Create DuckDB from Excel
│   └── set_active_dataset.py               # Switch active dataset
├── notebooks/
│   └── qbr_interactive_session.ipynb       # Interactive results
├── cache/
│   └── *.duckdb                            # DuckDB database files
├── data/
│   └── *.xlsx                              # Source Excel files
└── README.md                               # This file
```

## Data Setup

### Active Dataset Management

The system uses an `active: true` flag in knowledge files to determine which dataset to query:

```bash
# Check current active dataset
grep "active: true" .agents/datasets/*_knowledge.md
# Output: .agents/datasets/intersight_bookings_2026-04-27_knowledge.md:active: true

# Switch to a different dataset
python3 scripts/set_active_dataset.py 2026-04-24
# Output:
#   📊 Found 2 knowledge files
#   ✅ Set intersight_bookings_2026-04-24_knowledge.md as active
#   📝 Updated: .agents/datasets/intersight_bookings_2026-04-24_knowledge.md (active: true)
#   📝 Updated: .agents/datasets/intersight_bookings_2026-04-27_knowledge.md (active: false)

# Build new DuckDB cache from Excel
python3 scripts/build_duckdb_cache.py data/intersight_bookings_2026-04-27.xlsx
# Output:
#   📂 Loading: data/intersight_bookings_2026-04-27.xlsx
#   ✅ Loaded 455,994 rows × 115 columns
#   💾 Building cache: cache/intersight_bookings_2026-04-27.duckdb
#   ✅ DuckDB cache created: 128 MB
```

### For Existing Dataset (Intersight Bookings)

The system has multiple dataset versions available:
- **2026-04-24**: 455K rows
- **2026-04-27**: Latest data (active by default)

Each dataset has:
- DuckDB cache: `cache/intersight_bookings_<date>.duckdb`
- Knowledge file: `.agents/datasets/intersight_bookings_<date>_knowledge.md`

### For New Datasets

To use this system with a different dataset:

#### 1. Create DuckDB Cache

**Example**: Using the provided script (recommended):
```bash
python3 scripts/build_duckdb_cache.py data/your_sales_data.xlsx
# Output:
#   📂 Loading: data/your_sales_data.xlsx
#   ✅ Loaded 123,456 rows × 45 columns
#   💾 Creating cache: cache/your_sales_data_2026-04-27.duckdb
#   ✅ Cache created successfully (52 MB)
```

**Or manually** via Python:
```python
import duckdb
import pandas as pd

# Load your data (CSV, Excel, etc.)
df = pd.read_excel('your_data.xlsx')

# Create DuckDB database
conn = duckdb.connect('cache/your_dataset.duckdb')
conn.execute('CREATE TABLE bookings AS SELECT * FROM df')
conn.close()
```

#### 2. Create Knowledge File Adapter

Copy and customize the template:
```bash
cp .agents/datasets/intersight_bookings_2026-04-24_knowledge.md \
   .agents/datasets/your_sales_data_knowledge.md

# Edit the file with your schema information
```

**Example knowledge file structure**:
```yaml
---
name: Your Sales Data
active: true
duckdb: cache/your_sales_data.duckdb
source_file: data/your_sales_data.xlsx
---

# Dataset Adapter

## Columns
- revenue (DECIMAL): Monthly revenue amount
- region (TEXT): Sales region (North, South, East, West)
- product_name (TEXT): Product identifier

## Aliases
revenue: [REVENUE, sales, bookings]
region: [REGION, geography, territory]
product: [PRODUCT_NAME, item, sku]

## Metrics
total_revenue:
  column: REVENUE
  aggregation: SUM
  
## Dimensions
primary: [REGION]
secondary: [PRODUCT_NAME]

## Query Templates
[... customize for your data ...]
```

Then set it as active:
```bash
python3 scripts/set_active_dataset.py your_sales_data
```

## Usage Patterns

### Simple Aggregate

```bash
python3 scripts/qbr_runner.py "Show me Q3 bookings by segment"
```

**What happens**:
- Planner maps "segment" → SCMS_NAME column
- Generates SQL: `SELECT SCMS_NAME, SUM(ACTUAL_BOOKINGS) ...`
- Analyst executes, generates insights on top segment
- Presenter creates notebook cell with table + chart

### Year-over-Year Comparison

```bash
python3 scripts/qbr_runner.py "Show me pApp bookings by geography for Q3 FY26 with YoY"
```

**What happens**:
- Planner includes both Q3 FY26 (20263) and Q3 FY25 (20253)
- Analyst calculates YoY delta and growth %
- Insights highlight highest growth and largest decline
- Notebook shows side-by-side comparison

### Conversational Refinement

```bash
# Query 1
python3 scripts/qbr_runner.py "Show me Q3 bookings by geography"

# Query 2 (inherits filters from Query 1)
python3 scripts/qbr_runner.py "Now drill into EMEA"
```

**What happens**:
- Planner reads session.json, finds recent query
- Inherits any filters (e.g., product, time period)
- Adds EMEA filter, swaps to child dimension (LEVEL_2_NAME)
- Result shows EMEA breakdown

### Customer-Level with Auto-Limit

```bash
python3 scripts/qbr_runner.py "Show me top 100 customers by Q3 bookings"
```

**What happens**:
- Planner predicts ~5000 rows (customer cardinality)
- Auto-applies `LIMIT 100 ORDER BY ACTUAL_BOOKINGS DESC`
- Sets `auto_limit_applied: true`
- Chat summary includes notice about limited results

## Output Formats

### 1. Jupyter Notebook

**Location**: `notebooks/qbr_interactive_session.ipynb`

Each query adds 2 cells:
- **Markdown cell**: Header with insights
- **Code cell**: Query-aware Python with dynamic pivot tables

**Cell features**:
- **Smart presentation**: Layout adapts to query structure
  - 2D + YoY → Nested pivot tables (Geography rows × Segment columns)
  - 1D + YoY → Simple comparison table with bar chart
  - Multi-dimensional → Hierarchical pivot
- **Absolute paths**: Works from any working directory
- **Null-safe**: `pd.read_json()` handles null → NaN properly
- **Interactive tables**: Sortable, filterable (itables)
- **Dynamic charts**: Grouped bars, comparisons (plotly)
- **Self-contained**: Can be re-run independently

### 2. Chat Summary

Printed to console and saved in `03_presentation.json`:

```markdown
## Q3 FY26 pApp Bookings by Geography

**Source**: data/intersight_bookings_2026-04-24.xlsx | **Rows**: 3 | **Run**: RUN_20260427_abc123

### Insights
- 🌍 EMEA leads with $1.7M in Q3 FY26 (54% of total)
- ⭐ Top 2 geographies account for 97% of Q3 FY26 pApp bookings

### Summary
[table with results]

Full interactive results in notebook cell 3: notebooks/qbr_interactive_session.ipynb
```

### 3. Artifact Files

All intermediate files saved in `.agents/runtime/runs/<run_id>/`:
- `01_query_plan.json` - SQL and metadata from Planner
- `02_data.json` - Query results (max 1000 rows)
- `02_insights.json` - Insights with citations
- `03_presentation.json` - Presentation metadata

## Citation Contract

Every insight must include:

```json
{
  "text": "🌍 EMEA leads with $1.7M in Q3 FY26 (54% of total)",
  "citations": {
    "primary_value": 1729765.0,
    "metric": "ACTUAL_BOOKINGS",
    "filter_to_reproduce": "LEVEL_1_NAME='EMEA' AND FISCAL_QUARTER_ID=20263 AND IntersightConsumption='pApp'",
    "comparison_value": 3198734.0,
    "comparison_meaning": "total pApp bookings across all geographies in Q3 FY26"
  }
}
```

**No floating numbers allowed** - every claim must be verifiable via SQL.

## Agent Skills

### Query Planner (Agent 1)

**Skill**: `.agents/skills/qbr-query-planner/SKILL.md`

**Responsibilities**:
- Natural language understanding (zero regex)
- Business term → column mapping via knowledge file
- SQL generation with proper quoting
- Row count prediction and auto-limit application
- Conversational refinement detection

**Key decision**: If predicted >1000 rows, auto-applies LIMIT or aggregation.

### SQL Analyst (Agent 2)

**Skill**: `.agents/skills/qbr-sql-analyst/SKILL.md`

**Responsibilities**:
- SQL execution against DuckDB
- Hard safety threshold: raises error if >1000 rows
- Derived metrics calculation (YoY delta, growth %)
- Insight generation with mandatory citations
- Validation check execution

**Key decision**: No pass-through if >1000 rows - fails fast to force Planner correction.

### Result Presenter (Agent 3)

**Skill**: `.agents/skills/qbr-result-presenter/SKILL.md`

**Responsibilities**:
- Query structure analysis from `01_query_plan.json`
- Chart strategy pattern application (Phase 0, 2026-04-27):
  - Pattern 1: Hierarchy (≥2 nested dims) → sunburst/treemap
  - Pattern 2: Numeric pivots → `px.imshow` heatmap
  - Pattern 3: Long labels → truncate to 20 chars + hover detail
  - Pattern 4: Sizing → `height = max(500, 40 × category_count)`
- Dynamic pivot table and chart generation
- Jupyter notebook cell creation with absolute paths
- Null-safe data loading (`pd.read_json()` instead of JSON embedding)
- Chat summary generation with mandatory metadata

**Key decision**: Presentation layout dynamically adapts to query intent - nested pivots for multi-dimensional queries, comparison tables for YoY, hierarchical tables for drill-downs.

### Result Verifier (Agent 4)

**Skill**: `.agents/skills/qbr-result-verifier/SKILL.md` *(Added 2026-04-27)*

**Responsibilities**:
- Hard execution check via `jupyter nbconvert --execute`
- Citation reconciliation (insight claims vs. actual data)
- Required artifact & metadata validation
- Chart quality heuristics (hierarchy chart type, pivot rendering, label sizing, figure height)
- Insight quality heuristics (evidence links, specificity)

**Verdict model**:
- **PASS**: All checks passed
- **PASS_WITH_WARNINGS**: Quality concerns noted, no retry
- **FAIL**: Broken execution or critical error, triggers Presenter retry (max 2 attempts)

**Key decision**: On FAIL verdict, passes structured `presenter_retry_feedback` to Agent 3 for regeneration. On WARN, appends quality notes to chat summary without blocking.

**Phase 1+ (pending)**: SKILL proposal queue for human-approved improvements based on aggregated warnings.

## Session State

**File**: `.agents/runtime/session.json`

Tracks:
- Query history (last 10 queries)
- Applied filters and dimensions
- Learned term→column mappings
- Result artifact paths

**Used for**:
- Conversational refinement ("drill into X")
- Context inheritance across queries
- Term disambiguation

## Troubleshooting

### Notebook Hung or Unresponsive

**Cause**: Notebook file has grown too large (>5 MB) from accumulated query results.

**Check notebook size**:
```bash
ls -lh notebooks/qbr_interactive_session.ipynb
# If output shows >5 MB, the notebook needs cleanup
```

**Solution 1: Archive and Start Fresh (Recommended)**
```bash
cd /Users/abhijeetsinghx2/Documents/Appliance\ QBR/QBR_analysis

# Archive current notebook with timestamp
mv notebooks/qbr_interactive_session.ipynb \
   notebooks/qbr_interactive_session_archive_$(date +%Y%m%d_%H%M%S).ipynb

# System will create fresh notebook on next query
python3 scripts/qbr_runner.py "Show me Q3 bookings by geography"
```

**Solution 2: Restart Jupyter Kernel**
- In Jupyter: **Kernel → Restart Kernel**
- Or click the ⟳ button in toolbar
- This clears memory but keeps the notebook file

**Solution 3: Kill Hung Jupyter Process**
```bash
# Find the kernel process
ps aux | grep ipykernel

# Kill it (replace PID with actual process ID)
kill <PID>

# Reopen notebook in Jupyter
```

**Prevention**: Archive the notebook every 20-30 queries to keep it manageable.

### Query Failed: "SQL returned >1000 rows"

**Cause**: Planner didn't apply LIMIT when needed.

**Fix**: Planner will auto-correct on retry. Or be more specific:
- Instead of: "Show me all customers"
- Use: "Show me top 100 customers by bookings"

### Column Not Found

**Cause**: Business term not mapped in knowledge file.

**Example error**: Agent says "Column 'revenue' not found"

**Fix**: Add alias to knowledge file:
```yaml
aliases:
  revenue: [ACTUAL_BOOKINGS, total_bookings, sales]
  region: [LEVEL_1_NAME, geography, territory]
```

Then the agent will understand: "Show me revenue by region" → `SELECT LEVEL_1_NAME, SUM(ACTUAL_BOOKINGS) ...`

### No YoY Comparison

**Cause**: Query needs explicit "with YoY" or "year over year".

**Fix**: Add comparison request:
```bash
python3 scripts/qbr_runner.py "Show me Q3 bookings by geography with YoY"
```

### Session Memory Not Working

**Cause**: Session file may be corrupted or missing query history.

**Example**: You run "Now drill into EMEA" but agent doesn't remember your previous query about geographies.

**Fix**: Check `.agents/runtime/session.json` has `query_history` array:
```bash
cat .agents/runtime/session.json | grep -A 5 "query_history"
# Should show:
#   "query_history": [
#     {
#       "query": "Show me Q3 bookings by geography",
#       "run_id": "RUN_20260427_abc123",
#       ...
```

If empty or corrupted, start fresh:
```bash
# Backup corrupted session
mv .agents/runtime/session.json .agents/runtime/session.json.backup

# Runner will create new session on next query
python3 scripts/qbr_runner.py "Show me Q3 bookings by geography"
```

## Performance Considerations

### Large Datasets (455K+ rows)

**Safe**: DuckDB processes internally (columnar, fast)
- Source: 455,994 rows in Excel
- Cache: 455,994 rows in DuckDB
- Processing: 10K-455K rows scanned by DuckDB (milliseconds)
- Agent output: <=1000 rows (enforced)

**Why it works**: Heavy lifting stays in DuckDB's compiled C++ engine. Agents only see aggregated results.

### Query Complexity

- Simple aggregates: <1 second
- YoY with derived metrics: 1-2 seconds
- Customer-level with LIMIT: 2-3 seconds

### Concurrent Queries

**Phase 1 limitation**: Single-user mode. Concurrent queries may corrupt notebook.

**Phase 2**: Add lock file for multi-user safety (deferred).

## Phase 2 Enhancements (Future)

Deferred operational hardening:

1. **Knowledge Snapshot**: Copy knowledge file per run (prevents mid-run schema drift)
2. **Reviewer Agent**: Independent math verification and citation checking
3. **Notebook Archival**: Auto-archive cells after 50 queries, maintain TOC
4. **Lock File**: Prevent concurrent run corruption in multi-user scenarios

**When to implement**: If usage scales to multiple users or >50 queries per session.

## Testing

Validated test cases in `.agents/runtime/runs/RUN_20260427T145538_1ada63/TEST_REPORT.md`:

- ✅ Test 1: Simple aggregate (passed)
- ⏳ Test 2: YoY comparison (optional)
- ⏳ Test 3: Conversational refinement (optional)
- ⏳ Test 4: Customer-level with auto-limit (optional)

## Documentation

- **This file**: System overview and quick start
- **`.agents/AGENTS.md`**: System operating contract (section 7.9)
- **`.agents/PHASE1_COMPLETE.md`**: Implementation details
- **`.agents/IMPLEMENTATION_STATUS.md`**: Task-by-task build log
- **Agent skills**: `.agents/skills/*/SKILL.md` - Agent-specific instructions
- **Knowledge file**: `.agents/datasets/*.md` - Dataset schema and rules

## Contributing

### Adding New Datasets

**Example workflow**:

```bash
# Step 1: Build DuckDB cache
python3 scripts/build_duckdb_cache.py data/my_sales_data.xlsx
# Output: ✅ Cache created: cache/my_sales_data_2026-04-27.duckdb

# Step 2: Create knowledge file
cp .agents/datasets/intersight_bookings_2026-04-24_knowledge.md \
   .agents/datasets/my_sales_data_knowledge.md
# Edit the file with your schema (columns, aliases, metrics)

# Step 3: Set as active
python3 scripts/set_active_dataset.py my_sales_data
# Output: ✅ Set my_sales_data_knowledge.md as active

# Step 4: Test with a simple query
python3 scripts/qbr_runner.py "Show me total revenue by region"
```

### Extending Agent Capabilities

**Example**: Add support for median aggregation

Edit the appropriate skill file:
- Query understanding: `.agents/skills/qbr-query-planner/SKILL.md`
- SQL execution: `.agents/skills/qbr-sql-analyst/SKILL.md`
- Presentation: `.agents/skills/qbr-result-presenter/SKILL.md`

**In Planner SKILL.md**, add to the aggregation examples:
```markdown
### Aggregation Functions
- sum, average, count (already supported)
- median: Use `MEDIAN(column_name)`
- percentile: Use `PERCENTILE_CONT(0.95) WITHIN GROUP (ORDER BY column_name)`
```

**In Analyst SKILL.md**, add validation:
```markdown
### Derived Metrics
- If metric = 'median', verify result is sensible (not NULL, within expected range)
```

Skills are read by Cursor Agents at runtime - **no code changes needed**.

Then test:
```bash
python3 scripts/qbr_runner.py "Show me median bookings by geography"
```

## License

Internal use only - Cisco Intersight QBR Analysis System

## Support

For questions or issues:
1. Check `.agents/runtime/runs/<run_id>/TEST_REPORT.md` for diagnostic details
2. Review agent artifact files for debugging
3. Consult `.agents/AGENTS.md` section 7.9 for system operation

---

**Version**: Phase 1 (Operational)  
**Last Updated**: 2026-04-27  
**Status**: ✅ Production Ready
