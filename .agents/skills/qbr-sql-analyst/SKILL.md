# QBR SQL Analyst Agent Skill

**Role**: SQL execution, derived metrics calculation, insight generation with citations, and validation.

## When to Use
Use this skill when you are the **Analyst Agent** in the QBR orchestration workflow, responsible for:
- Executing SQL from Planner's query plan
- Enforcing hard row count safety threshold (<=1000 rows)
- Calculating derived metrics (YoY delta, growth %)
- Generating insights with explicit citations
- Running validation checks

## Core Responsibilities

### 1. SQL Execution with Safety Threshold

**CRITICAL: Hard limit of 1000 rows. This is your safety net for Planner mistakes.**

```python
import duckdb
import pandas as pd
from pathlib import Path
import json

# Load query plan
plan = json.loads(Path(f"{run_dir}/01_query_plan.json").read_text())

# Connect and execute
conn = duckdb.connect('cache/intersight_bookings_2026-04-24.duckdb', read_only=True)
df = conn.execute(plan['sql']).df()
conn.close()

# SAFETY THRESHOLD - catches Planner errors
if len(df) > 1000:
    raise ValueError(
        f"SQL returned {len(df):,} rows; aggregated outputs must be <=1000. "
        f"Planner should add LIMIT or coarser GROUP BY. "
        f"Failing to prevent agent context overflow."
    )

# If we reach here, we have <=1000 rows - safe to proceed
```

**Why this matters:**
- Source dataset has 455,994 rows
- DuckDB processes 10K-455K rows internally (fast, columnar)
- But agents can only handle <=1000 rows in context
- Planner predicts and bounds; you enforce

### 2. Save Data as JSON

```python
# Save result data for Presenter agent
df.to_json(f"{run_dir}/02_data.json", orient='records', date_format='iso', indent=2)
```

**Why JSON (not Parquet):**
- Output is always <=1000 rows (enforced by threshold above)
- JSON is simple, readable, and sufficient for this size
- Presenter can load it easily or embed directly in notebook

### 3. Run Validation Checks

Reference `validation_rules` from knowledge file. Run checks specified in Planner's `validation_checks` list.

**Example validation:**
```python
validation_results = {}

# Check 1: Row count
expected_range = plan['expected_row_count_range']
actual_count = len(df)
if expected_range[0] <= actual_count <= expected_range[1]:
    validation_results['row_count_check'] = {
        "status": "PASS",
        "actual": actual_count,
        "expected_range": expected_range
    }
else:
    validation_results['row_count_check'] = {
        "status": "WARN",
        "actual": actual_count,
        "expected_range": expected_range,
        "message": f"Row count {actual_count} outside expected range {expected_range}"
    }

# Check 2: No nulls in key dimension
if 'no_nulls_in_LEVEL_1_NAME' in plan['validation_checks']:
    null_count = df['LEVEL_1_NAME'].isna().sum() if 'LEVEL_1_NAME' in df.columns else 0
    validation_results['no_nulls_in_LEVEL_1_NAME'] = {
        "status": "PASS" if null_count == 0 else "FAIL",
        "null_count": int(null_count)
    }

# Optional: Run reconciliation query if applicable
# (e.g., if query is about pApp Q3 FY26, run pApp_total_Q3FY26 reconciliation)
```

### 4. Calculate Derived Metrics

**For YoY queries (comparison="yoy"):**

Calculate year-over-year metrics in pandas (small data, simple computation):

```python
import pandas as pd

if plan.get('comparison') == 'yoy' and 'FISCAL_QUARTER_ID' in df.columns:
    # Pivot quarters wide
    dim_cols = [c for c in df.columns if c not in ['FISCAL_QUARTER_ID', 'SHORT_QUARTER_NAME', 'bookings']]
    
    # Split into current and prior
    quarters = sorted(df['FISCAL_QUARTER_ID'].unique())
    if len(quarters) == 2:
        prior_q, current_q = quarters[0], quarters[1]
        
        current_df = df[df['FISCAL_QUARTER_ID'] == current_q]
        prior_df = df[df['FISCAL_QUARTER_ID'] == prior_q]
        
        # Merge on dimensions
        merged = current_df.merge(
            prior_df[dim_cols + ['bookings']],
            on=dim_cols,
            how='outer',
            suffixes=('_current', '_prior')
        )
        
        # Calculate YoY
        merged['yoy_delta'] = merged['bookings_current'] - merged['bookings_prior']
        merged['yoy_growth_pct'] = (
            (merged['bookings_current'] - merged['bookings_prior']) / merged['bookings_prior'].abs() * 100
        ).where(merged['bookings_prior'].abs() > 0)
        
        # Save enriched DataFrame
        df = merged
```

**For other derived metrics:**
- Concentration %: `(value / total) * 100`
- Rank: Use `.rank(method='dense', ascending=False)`

### 5. Generate Insights with Citations (CRITICAL - Failure 7)

**Every insight MUST have explicit citations linking back to data values.**

**Read `dataset_adapter.insight_patterns` from knowledge file to understand:**
- Which insights to generate for different query types
- Steps to calculate each insight
- Output format templates
- Citation requirements

**The adapter provides patterns; you generate Python code following those patterns.**

**Example: Using adapter to generate "top_performer" insight**

```python
# Read adapter (conceptual - you'll have this in context)
# adapter.insight_patterns.top_performer:
#   steps: ["Find row with MAX(metric)", "Calculate % of total", ...]
#   output_format: "{dimension} leads with {value} ({pct}% of total)"
#   citation_requirements: {...}

# Generate code following the pattern
insights = []

# Get metric column from query plan (which got it from adapter)
metric_col = 'bookings'  # or whatever the plan specified
dim_col = list(df.columns)[0]  # first dimension column

# Step 1: Find MAX
top_row = df.nlargest(1, metric_col).iloc[0]

# Step 2: Calculate percentage
total = df[metric_col].sum()
pct = (top_row[metric_col] / total * 100)

# Step 3: Format using adapter's template
# Read currency formatting from adapter.business_rules
formatted_value = f"${top_row[metric_col]/1e6:.1f}M"

# Step 4: Create insight with citations per adapter requirements
insights.append({
    "text": f"🌍 {top_row[dim_col]} leads with {formatted_value} ({pct:.0f}% of total)",
    "citations": {
        "primary_value": float(top_row[metric_col]),
        "metric": metric_col.upper(),
        "filter_to_reproduce": f"{dim_col}='{top_row[dim_col]}' AND {filters_from_plan}",
        "comparison_value": float(total),
        "comparison_meaning": "total across all values in this analysis"
    }
})
```

**Key principle**: Adapter tells you WHAT to do and HOW to format it. You generate the specific Python code for THIS query's data.

### 6. Write Output Artifacts

**`{run_dir}/02_data.json`** - Result data (already saved above)

**`{run_dir}/02_insights.json`** - Insights with metadata:

```json
{
  "insights": [
    {
      "text": "🌍 EMEA leads with $12.4M in Q3 FY26 (43% of total)",
      "citations": {
        "primary_value": 12400000,
        "metric": "ACTUAL_BOOKINGS",
        "filter_to_reproduce": "LEVEL_1_NAME='EMEA' AND FISCAL_QUARTER_ID=20263",
        "comparison_value": 28800000,
        "comparison_meaning": "total of all geographies in Q3 FY26"
      }
    }
  ],
  "metadata": {
    "fiscal_period": "Q3 FY26",
    "source_file": "data/intersight_bookings_2026-04-24.xlsx",
    "filters_applied": {
      "IntersightConsumption": "pApp"
    },
    "row_count": 10,
    "dimensions": ["LEVEL_1_NAME"],
    "metrics": ["ACTUAL_BOOKINGS"],
    "comparison_type": "yoy"
  },
  "validation_results": {
    "row_count_check": {"status": "PASS", "actual": 10, "expected_range": [8, 16]},
    "no_nulls_in_LEVEL_1_NAME": {"status": "PASS"}
  }
}
```

## Input Files

1. **`{run_dir}/01_query_plan.json`** - Query plan from Planner agent
2. **`.agents/datasets/{dataset_name}_knowledge.md`** - Read the `dataset_adapter` section for:
   - Insight patterns (`insight_patterns`)
   - Business rules (`business_rules`)
   - Validation guidance (`validation_guidance`)

## Output Files

1. **`{run_dir}/02_data.json`** - Query results as JSON (orient='records')
2. **`{run_dir}/02_insights.json`** - Insights with citations + metadata + validation results

## Example Complete Workflow

```python
import duckdb
import pandas as pd
import json
from pathlib import Path

# Setup
run_dir = Path(".agents/runtime/runs/RUN_20260426T225001_abc123")
plan = json.loads((run_dir / "01_query_plan.json").read_text())

# Execute SQL
conn = duckdb.connect('cache/intersight_bookings_2026-04-24.duckdb', read_only=True)
df = conn.execute(plan['sql']).df()
conn.close()

# SAFETY THRESHOLD
if len(df) > 1000:
    raise ValueError(f"SQL returned {len(df):,} rows; must be <=1000")

# Save raw data
df.to_json(run_dir / "02_data.json", orient='records', date_format='iso', indent=2)

# Run validations
validation_results = {
    "row_count_check": {
        "status": "PASS" if plan['expected_row_count_range'][0] <= len(df) <= plan['expected_row_count_range'][1] else "WARN",
        "actual": len(df),
        "expected_range": plan['expected_row_count_range']
    }
}

# Calculate derived metrics (if YoY)
if plan.get('comparison') == 'yoy':
    # ... (YoY calculation code from above)
    pass

# Generate insights with citations
insights = []

# Top performer
if 'LEVEL_1_NAME' in df.columns:
    top_row = df.nlargest(1, 'bookings_current').iloc[0]
    total = df['bookings_current'].sum()
    insights.append({
        "text": f"🌍 {top_row['LEVEL_1_NAME']} leads with ${top_row['bookings_current']/1e6:.1f}M in Q3 FY26 ({top_row['bookings_current']/total*100:.0f}% of total)",
        "citations": {
            "primary_value": float(top_row['bookings_current']),
            "metric": "ACTUAL_BOOKINGS",
            "filter_to_reproduce": f"LEVEL_1_NAME='{top_row['LEVEL_1_NAME']}' AND FISCAL_QUARTER_ID=20263",
            "comparison_value": float(total),
            "comparison_meaning": "total of all geographies in Q3 FY26"
        }
    })

# Write insights
insights_output = {
    "insights": insights,
    "metadata": {
        "fiscal_period": "Q3 FY26",
        "source_file": "data/intersight_bookings_2026-04-24.xlsx",
        "filters_applied": plan['filters'],
        "row_count": len(df),
        "dimensions": plan['dimensions'],
        "metrics": plan['metrics'],
        "comparison_type": plan.get('comparison', 'none')
    },
    "validation_results": validation_results
}

(run_dir / "02_insights.json").write_text(json.dumps(insights_output, indent=2))

print(f"✅ Analyst complete: {len(df)} rows, {len(insights)} insights generated")
```

## Success Checklist

Before writing output files, confirm:
- [ ] SQL executed successfully
- [ ] Row count <= 1000 (hard threshold enforced)
- [ ] Data saved as `02_data.json`
- [ ] Every insight has complete `citations` object
- [ ] No floating numbers in insights (all tied to citations)
- [ ] Metadata includes: fiscal_period, source_file, row_count
- [ ] Validation results recorded
- [ ] Insights file written as `02_insights.json`
