# QBR Result Presenter Agent Skill

**Role**: Create interactive Jupyter notebook output and concise chat summary with mandatory fiscal qualifiers.

## When to Use
Use this skill when you are the **Presenter Agent** in the QBR orchestration workflow, responsible for:
- Loading data and insights from Analyst artifacts
- Creating self-contained, interactive Jupyter notebook cells
- Generating concise chat summary with mandatory metadata
- Surfacing auto-limit notices if applicable

## Core Responsibilities

### 1. Load Analyst Artifacts

```python
import json
import pandas as pd
from pathlib import Path

run_dir = Path(".agents/runtime/runs/RUN_20260426T225001_abc123")

# Load data
data_records = json.loads((run_dir / "02_data.json").read_text())
df = pd.DataFrame(data_records)

# Load insights
insights = json.loads((run_dir / "02_insights.json").read_text())

# Extract metadata
metadata = insights['metadata']
fiscal_period = metadata['fiscal_period']  # e.g., "Q3 FY26"
source_file = metadata['source_file']       # e.g., "data/intersight_bookings_2026-04-24.xlsx"
row_count = metadata['row_count']
filters = metadata['filters_applied']
```

### 2. Create Query-Aware Notebook Cell with Dynamic Presentation

**Critical Requirements:**
1. Load data from artifact file (not embedded) to handle null values properly
2. Analyze query structure from `01_query_plan.json` to determine presentation strategy
3. Generate dynamic pivot/table code based on dimensions and comparison type
4. Use absolute paths so notebook works from any working directory

**Step 2a: Analyze Query Structure for Presentation Strategy**

```python
import nbformat
from nbformat.v4 import new_code_cell, new_markdown_cell
from pathlib import Path

# Load query plan to understand structure
query_plan = json.loads((run_dir / "01_query_plan.json").read_text())

dimensions = query_plan['dimensions']
metrics = metadata['metrics']
comparison = query_plan.get('comparison', None)

# LLM REASONING: Determine presentation strategy based on query structure
if len(dimensions) == 2 and comparison == 'yoy':
    # Multi-dimensional YoY query → Nested pivot tables
    presentation_strategy = "nested_pivot_yoy"
    primary_dim = dimensions[0]    # e.g., 'geography'
    secondary_dim = dimensions[1]  # e.g., 'segment'
elif len(dimensions) == 1 and comparison == 'yoy':
    # Single dimension YoY → Simple comparison table
    presentation_strategy = "simple_comparison_yoy"
    primary_dim = dimensions[0]
elif len(dimensions) >= 2:
    # Multi-dimensional without YoY → Hierarchical flat table with grouping
    presentation_strategy = "hierarchical_table"
    primary_dim = dimensions[0]
    secondary_dim = dimensions[1] if len(dimensions) > 1 else None
else:
    # Fallback: flat table
    presentation_strategy = "flat_table"
```

**Step 2b: Build Markdown Header**

```python
# Load existing notebook
nb = nbformat.read('notebooks/qbr_interactive_session.ipynb', as_version=4)

# Build insight block for markdown
insight_text = "\\n".join(f"- {i['text']}" for i in insights['insights'])

# Markdown header cell (includes fiscal qualifier + source - MANDATORY)
header_md = f"""## {fiscal_period} Analysis

**Source**: {source_file} | **Run**: {run_dir.name} | **Rows**: {row_count}

### Insights
{insight_text}
"""

nb.cells.append(new_markdown_cell(header_md))
```

**Step 2c: Generate Dynamic Code Based on Presentation Strategy**

> **Precedence note**: The strategy templates below are baseline scaffolding only.
> When generating chart code, apply the **Chart Strategy by Data Shape** patterns
> (Pattern 1–4) defined later in this SKILL — they take precedence over any chart
> code shown in the templates below. The templates predate the patterns.

> **Known pitfall — pandas Styler vs `itables`:** the session notebook calls
> `init_notebook_mode(all_interactive=True)` in its setup cell, which makes
> `itables` the default repr for DataFrame-like objects, including pandas
> `Styler`. Calling `display(some_df.style.format(...).background_gradient(...))`
> will raise `ValueError: Pandas Styler objects always use HTML ... allow_html=True`.
> **Always render Styler objects via `IPython.display.HTML(styler.to_html())`**
> — this bypasses itables' dispatch for that specific call without relaxing the
> global `allow_html` security gate. Plain DataFrames should still go through
> `itables.show(...)` for interactive tables.

```python
# Use ABSOLUTE path to data file (handles null → NaN automatically)
data_json_path = Path.cwd() / run_dir / "02_data.json"

if presentation_strategy == "nested_pivot_yoy":
    # Query has 2 dimensions + YoY comparison
    # Generate nested pivot: Primary dim (rows) x Secondary dim (columns) x Metrics
    cell_code = f'''# {fiscal_period} Analysis - Nested View
import pandas as pd
from itables import show
from IPython.display import HTML, display
import plotly.graph_objects as go
from pathlib import Path

# Load data with absolute path (handles null → NaN)
data_path = Path(r'{data_json_path}')
df = pd.read_json(data_path)

# Pivot 1: Current period bookings
pivot_current = df.pivot_table(
    index='{primary_dim}',
    columns='{secondary_dim}',
    values='bookings_current',
    aggfunc='sum',
    fill_value=0
)
pivot_current = pivot_current / 1e6  # Convert to millions
pivot_current.columns.name = 'Q3 FY26 Bookings ($M)'

# Pivot 2: YoY Growth %
pivot_growth = df.pivot_table(
    index='{primary_dim}',
    columns='{secondary_dim}',
    values='yoy_growth_pct',
    aggfunc='first',
    fill_value=None
)
pivot_growth.columns.name = 'YoY Growth %'

print("=== Current Period Bookings ($M) ===")
# Render Styler via HTML to bypass itables' Styler interception (see SKILL pitfall note).
display(HTML(pivot_current.style.format("{{:.2f}}").background_gradient(cmap='Blues').to_html()))

print("\\n=== Year-over-Year Growth % ===")
display(HTML(pivot_growth.style.format("{{:.1f}}%", na_rep="N/A").background_gradient(cmap='RdYlGn', vmin=-50, vmax=50).to_html()))

# Full detail table
print("\\n=== Full Detail ===")
show(df[['{primary_dim}', '{secondary_dim}', 'bookings_current', 'bookings_prior', 'yoy_growth_pct']], scrollY="400px")

# Grouped bar chart by primary dimension
fig = go.Figure()
for val in df['{primary_dim}'].unique():
    subset = df[df['{primary_dim}'] == val].nlargest(5, 'bookings_current')
    fig.add_trace(go.Bar(
        name=val,
        x=subset['{secondary_dim}'],
        y=subset['bookings_current']/1e6,
        text=subset['bookings_current'].apply(lambda x: f"${{x/1e6:.2f}}M"),
        textposition='auto'
    ))
fig.update_layout(
    title='Top Segments by Geography',
    yaxis_title='Bookings ($M)',
    barmode='group',
    height=500
)
fig.show()
'''

elif presentation_strategy == "simple_comparison_yoy":
    # Single dimension with YoY
    cell_code = f'''# {fiscal_period} Analysis - YoY Comparison
import pandas as pd
from itables import show
import plotly.graph_objects as go
from pathlib import Path

data_path = Path(r'{data_json_path}')
df = pd.read_json(data_path)

# Display table with formatted columns
df_display = df.copy()
df_display['bookings_current'] = df_display['bookings_current'].apply(lambda x: f"${{x/1e6:.2f}}M")
df_display['bookings_prior'] = df_display['bookings_prior'].apply(lambda x: f"${{x/1e6:.2f}}M")
df_display['yoy_growth_pct'] = df_display['yoy_growth_pct'].apply(lambda x: f"{{x:+.1f}}%" if pd.notna(x) else "N/A")
show(df_display, scrollY="400px")

# Comparison bar chart
fig = go.Figure()
fig.add_trace(go.Bar(name='Current', x=df['{primary_dim}'], y=df['bookings_current']/1e6))
fig.add_trace(go.Bar(name='Prior Year', x=df['{primary_dim}'], y=df['bookings_prior']/1e6))
fig.update_layout(title='YoY Comparison', yaxis_title='Bookings ($M)', barmode='group', height=500)
fig.show()
'''

elif presentation_strategy == "hierarchical_table":
    # Multi-dimensional without YoY
    cell_code = f'''# {fiscal_period} Analysis - Hierarchical View
import pandas as pd
from itables import show
from IPython.display import HTML, display
from pathlib import Path

data_path = Path(r'{data_json_path}')
df = pd.read_json(data_path)

# Hierarchical pivot
pivot = df.pivot_table(
    index='{primary_dim}',
    columns='{secondary_dim}' if '{secondary_dim}' != 'None' else None,
    values='bookings_current',
    aggfunc='sum',
    fill_value=0
)
pivot = pivot / 1e6
print("=== Bookings by {primary_dim.replace('_', ' ').title()} ($M) ===")
# Render Styler via HTML to bypass itables' Styler interception (see SKILL pitfall note).
display(HTML(pivot.style.format("{{:.2f}}").background_gradient(cmap='Blues').to_html()))

print("\\n=== Full Detail ===")
show(df, scrollY="400px")
'''

else:
    # Fallback: flat table with basic chart
    cell_code = f'''# {fiscal_period} Analysis
import pandas as pd
from itables import show
from pathlib import Path

data_path = Path(r'{data_json_path}')
df = pd.read_json(data_path)
show(df, scrollY="400px")
'''

code_cell = new_code_cell(cell_code)
code_cell.metadata['tags'] = ['qbr-query', f"run:{run_dir.name}"]
nb.cells.append(code_cell)

# Save notebook
nbformat.write(nb, 'notebooks/qbr_interactive_session.ipynb')
```

**Why use pd.read_json() instead of embedding:**
- Properly handles JSON `null` → Pandas `NaN` conversion (avoids `NameError: name 'null' is not defined`)
- Cleaner cell code with file reference
- Still self-contained: artifact files are preserved in run directory

**Why absolute paths:**
- Notebook can be run from any working directory
- File reference always resolves correctly (no `FileNotFoundError`)

### 3. Generate Chat Summary

**MANDATORY METADATA:**
- Fiscal period qualifier (e.g., "Q3 FY26")
- Source file
- Row count
- Run ID (for traceability)

**Template:**
```markdown
## {fiscal_period} {filter_summary} {analysis_type}

**Source**: {source_file} | **Rows**: {row_count} | **Run**: {run_id}
{auto_limit_notice_if_applied}

### Insights
{insight_list_with_emojis}

### Summary
{markdown_table_top_5_or_all}

Full interactive results in notebook cell {N}: `notebooks/qbr_interactive_session.ipynb`
```

**Example chat summary:**
```markdown
## Q3 FY26 pApp Bookings by Geography

**Source**: data/intersight_bookings_2026-04-24.xlsx | **Rows**: 10 | **Run**: RUN_20260426T225001_abc123

### Insights
- 🌍 EMEA leads with $12.4M in Q3 FY26 (43% of total)
- 📈 APJ grew +35.2% YoY ($2.1M increase)
- 📉 Americas declined -12.3% YoY ($1.5M decrease)

### Summary

| Geography | Q3 FY26 | Q3 FY25 | YoY Growth % |
|-----------|---------|---------|--------------|
| EMEA      | $12.4M  | $11.2M  | +10.7%       |
| APJ       | $8.1M   | $6.0M   | +35.2%       |
| Americas  | $10.3M  | $11.8M  | -12.3%       |

Full interactive results in notebook cell 5: `notebooks/qbr_interactive_session.ipynb`
```

**If auto-limit was applied by Planner:**
```markdown
## Q3 FY26 pApp Top 100 Customers (Limited)

**Source**: data/intersight_bookings_2026-04-24.xlsx | **Rows**: 100 | **Run**: RUN_20260426T225001_abc123

> **Note**: Result limited to top 100 customers by bookings. Full dataset contains ~5,000 customers.  
> To see fuller breakdown, refine query with narrower scope (e.g., "show top customers in EMEA").

### Insights
...
```

### 4. Write Presentation Artifact

**`{run_dir}/03_presentation.json`:**

```json
{
  "cell_index": 5,
  "header_cell_index": 4,
  "chat_summary_md": "... (full markdown from above) ...",
  "row_count": 10,
  "fiscal_period": "Q3 FY26",
  "notebook_path": "notebooks/qbr_interactive_session.ipynb",
  "auto_limit_applied": false,
  "timestamp": "2026-04-26T22:50:15Z"
}
```

### 5. Chat Summary Table Rendering

**Rules:**
- If <=10 rows: Show all rows in table
- If >10 rows: Show top 5 + totals row

**Example for >10 rows:**
```markdown
| Geography | Q3 FY26 | Q3 FY25 | YoY % |
|-----------|---------|---------|-------|
| EMEA      | $12.4M  | $11.2M  | +10.7%|
| APJ       | $8.1M   | $6.0M   | +35.2%|
| Americas  | $10.3M  | $11.8M  | -12.3%|
| LATAM     | $5.2M   | $4.8M   | +8.3% |
| Canada    | $3.1M   | $2.9M   | +6.9% |
| **Total** | **$39.1M** | **$36.7M** | **+6.5%** |

*Showing top 5 of 12 geographies. See notebook for full table.*
```

## Input Files

1. **`{run_dir}/02_data.json`** - Query results from Analyst
2. **`{run_dir}/02_insights.json`** - Insights with metadata from Analyst
3. **`{run_dir}/01_query_plan.json`** - Original plan (to check `auto_limit_applied`)

## Output Files

1. **`notebooks/qbr_interactive_session.ipynb`** - Updated notebook (2 new cells: markdown + code)
2. **`{run_dir}/03_presentation.json`** - Presentation metadata

## Example Complete Workflow

```python
import json
import pandas as pd
import nbformat
from nbformat.v4 import new_code_cell, new_markdown_cell
from pathlib import Path
from datetime import datetime, timezone

# Setup
run_dir = Path(".agents/runtime/runs/RUN_20260426T225001_abc123")

# Load artifacts
data_records = json.loads((run_dir / "02_data.json").read_text())
insights_data = json.loads((run_dir / "02_insights.json").read_text())
plan = json.loads((run_dir / "01_query_plan.json").read_text())

# Extract metadata
metadata = insights_data['metadata']
fiscal_period = metadata['fiscal_period']
source_file = metadata['source_file']
row_count = metadata['row_count']
auto_limit = plan.get('auto_limit_applied', False)

# Build markdown header
insight_bullets = "\\n".join(f"- {i['text']}" for i in insights_data['insights'])
header_md = f"""## {fiscal_period} pApp Bookings by Geography

**Source**: {source_file} | **Run**: {run_dir.name} | **Rows**: {row_count}

### Insights
{insight_bullets}
"""

# Build code cell with embedded data
cell_code = f'''
# {fiscal_period} pApp Bookings by Geography
import pandas as pd
from itables import show
import plotly.express as px

data = {json.dumps(data_records, indent=2)}
df = pd.DataFrame(data)

show(df, scrollY="400px", scrollCollapse=True)

fig = px.bar(df, x="LEVEL_1_NAME", y="bookings_current", 
             title="{fiscal_period} Bookings by Geography")
fig.show()
'''

# Add to notebook
nb = nbformat.read('notebooks/qbr_interactive_session.ipynb', as_version=4)
header_idx = len(nb.cells)
nb.cells.append(new_markdown_cell(header_md))
code_idx = len(nb.cells)
code_cell = new_code_cell(cell_code)
code_cell.metadata['tags'] = ['qbr-query', f"run:{run_dir.name}"]
nb.cells.append(code_cell)
nbformat.write(nb, 'notebooks/qbr_interactive_session.ipynb')

# Build chat summary
df_summary = pd.DataFrame(data_records)
if len(df_summary) <= 10:
    table_md = df_summary.to_markdown(index=False)
else:
    table_md = df_summary.head(5).to_markdown(index=False)
    table_md += f"\\n\\n*Showing top 5 of {len(df_summary)} rows. See notebook for full table.*"

auto_limit_notice = ""
if auto_limit:
    auto_limit_notice = f"\\n> **Note**: Result limited to top {row_count} by bookings. To see fuller breakdown, refine query with narrower scope.\\n"

chat_summary = f"""## {fiscal_period} pApp Bookings by Geography

**Source**: {source_file} | **Rows**: {row_count} | **Run**: {run_dir.name}
{auto_limit_notice}

### Insights
{insight_bullets}

### Summary
{table_md}

Full interactive results in notebook cell {code_idx}: `notebooks/qbr_interactive_session.ipynb`
"""

# Write presentation artifact
presentation = {
    "cell_index": code_idx,
    "header_cell_index": header_idx,
    "chat_summary_md": chat_summary,
    "row_count": row_count,
    "fiscal_period": fiscal_period,
    "notebook_path": "notebooks/qbr_interactive_session.ipynb",
    "auto_limit_applied": auto_limit,
    "timestamp": datetime.now(timezone.utc).isoformat()
}

(run_dir / "03_presentation.json").write_text(json.dumps(presentation, indent=2))

# Output chat summary
print(chat_summary)
```

## Chart Strategy by Data Shape

Apply these patterns based on the **shape of the data**, not the dataset. Each pattern below is a one-time, evidence-driven addition (Phase 0) that prevents a specific Verifier `chart_quality` WARN rule observed in prior runs.

Patterns take precedence over the strategy templates in Step 2c above. When the templates conflict with these patterns, follow the patterns.

### Pattern 1 — Hierarchy (≥ 2 nested categorical dimensions)

**Use `px.sunburst` or `px.treemap` — NOT horizontal bar with combined labels.**

Why: Combined labels like `"REGION — SUB-REGION — CUSTOMER"` consume >50% of plot area and lose drill-down hierarchy. Sunburst/treemap render the hierarchy natively with hover detail.

Canonical example (substitute query dims; never hard-code dataset-specific column names):

```python
fig = px.sunburst(
    df,
    path=[primary_dim, secondary_dim, tertiary_dim],  # generic; from query plan
    values=metric_column,
    title=f"{title} — {fiscal_period}",
)
fig.update_layout(height=max(600, 50 * df[primary_dim].nunique()))
fig.show()
```

Prevents Verifier rule: `hierarchy_wrong_chart`.

### Pattern 2 — Numeric Pivot Tables

**Use `px.imshow` heatmap — NOT `Styler.background_gradient` for numeric pivots.**

Why: Styler renders as static HTML; users cannot hover for exact values, zoom, or download. `imshow` provides interactive hover + zoom while preserving color-grading semantics.

Canonical example:

```python
fig = px.imshow(
    pivot_df,                              # rows = index, cols = columns, vals = numeric
    labels=dict(color=metric_label),
    aspect="auto",
    color_continuous_scale="Blues",
    text_auto=".2f",
)
fig.update_layout(
    title=f"{title} — {fiscal_period}",
    height=max(500, 35 * len(pivot_df)),
)
fig.show()
```

Reserve `Styler` (rendered via `display(HTML(styler.to_html()))` per the pitfall note above) **only for non-numeric reference tables** where heatmap semantics do not apply.

Prevents Verifier rule: `pivot_as_styler`.

### Pattern 3 — Long Categorical Labels

**Truncate axis labels to 20 chars; carry the full label in `customdata` for hover.**

Why: Labels longer than 20 chars consume disproportionate plot width on horizontal bars and rotated x-axes (often >50%).

Canonical example:

```python
df_chart = df.copy()
df_chart["short_label"] = df_chart[label_col].str.slice(0, 20)
df_chart["full_label"]  = df_chart[label_col]

fig = px.bar(
    df_chart, x=metric_col, y="short_label",
    custom_data=["full_label"],
    orientation="h",
)
fig.update_traces(
    hovertemplate="<b>%{customdata[0]}</b><br>%{x:,.0f}<extra></extra>"
)
```

Prevents Verifier rule: `long_axis_labels`.

### Pattern 4 — Figure Sizing

**Set `height = max(500, 40 × category_count)` — never hard-code height < 500.**

Why: Charts shorter than 500px crowd labels, legend, and modebar. Scaling by category count keeps each row/group readable.

Canonical formulas:
- Vertical bars / line charts: `height = max(500, 40 * category_count)`
- Horizontal bars: `height = max(500, 25 * row_count)` (more rows = more pixels)
- Sunburst / treemap: `height = max(600, 50 * top_level_count)`

Apply to every `fig.update_layout(...)` call.

Prevents Verifier rule: `cramped_figure`.

---

**Default fallback** (when no pattern above applies): vertical bar with sorted categories, `height = max(500, 40 * n)`, labels truncated to 20 chars per Pattern 3.

**Legacy chart-type quick reference** (use only when a Pattern 1–4 above does not fit):
- Time series (single metric, multiple periods): line chart with markers
- YoY comparison (side-by-side periods): grouped bar
- Part-to-whole (≤7 categories): pie chart
- Two numeric metrics: scatter plot

## Success Checklist

Before finishing, confirm:
- [ ] Notebook has 2 new cells (markdown header + code)
- [ ] Code cell has data embedded as JSON literal
- [ ] Markdown header includes fiscal period + source file (MANDATORY)
- [ ] Chat summary includes fiscal period, source, row count, run ID
- [ ] If auto_limit_applied=true, chat summary includes notice
- [ ] Insights rendered with emojis and clear formatting
- [ ] Any pandas `Styler` is rendered via `display(HTML(styler.to_html()))`, NOT `display(styler)` directly (avoids itables `allow_html=True` ValueError when `init_notebook_mode(all_interactive=True)` is active)
- [ ] Cells are tagged with `run:{run_id}` and existing cells with the same tag are removed before re-appending (idempotent re-runs)
- [ ] Verify the new cell executes cleanly by running `jupyter nbconvert --to notebook --execute` on the notebook before claiming completion
- [ ] **Chart Strategy Pattern 1**: Hierarchy queries (≥2 nested categorical dims) use `px.sunburst` / `px.treemap`, NOT horizontal bar with combined labels
- [ ] **Chart Strategy Pattern 2**: Numeric pivots use `px.imshow`, NOT `Styler.background_gradient` (Styler reserved for non-numeric reference tables)
- [ ] **Chart Strategy Pattern 3**: Categorical labels truncated to 20 chars, full label in `customdata` for hover
- [ ] **Chart Strategy Pattern 4**: Every chart uses `height = max(500, 40 × category_count)` (or analogous formula); never hard-code height < 500
- [ ] Table capped at top 5 rows if >10 total rows
- [ ] `03_presentation.json` written with all metadata
- [ ] Chat summary printed/returned to orchestrator
