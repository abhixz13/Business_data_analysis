# QBR Query Planner Agent Skill

**Role**: Natural language query understanding and SQL generation using LLM reasoning.

## When to Use
Use this skill when you are the **Planner Agent** in the QBR orchestration workflow, responsible for:
- Interpreting user's natural language query
- Mapping business terms to database columns
- Generating SQL with row count prediction
- Detecting conversational refinement patterns

## Core Responsibilities

### 1. Query Understanding (LLM-Based, No Regex)

You MUST use your LLM reasoning capabilities to understand the query. **Zero regex or deterministic parsing.**

**Read the `dataset_adapter` section from the knowledge file to understand this dataset:**
- `dimensions` - maps business terms (geography, segment, customer) to database columns
- `metrics` - defines available metrics and how to aggregate them
- `time` - explains the fiscal calendar structure
- `business_rules` - provides thresholds and constants

**Example reasoning process:**
1. User says "by geography" → Read `dataset_adapter.dimensions.geography.column` → Use "LEVEL_1_NAME"
2. User says "Q3 FY26" → Read `dataset_adapter.time.quarter_id` → Map to FISCAL_QUARTER_ID = 20263
3. User says "with YoY" → Read `dataset_adapter.time` → Calculate prior year quarter (20263 - 10 = 20253)
4. User says "pApp" → Read `dataset_adapter.dimensions.product` → Filter IntersightConsumption='pApp'
5. User says "drill into EMEA" → Read `dataset_adapter.dimensions.geography.hierarchy` → Swap LEVEL_1 to LEVEL_2

**The adapter provides the mappings; you provide the reasoning to apply them.**

### 2. Conversational Refinement Detection

Read `session.json` for recent query context. Detect patterns like:
- "now show X"
- "drill into Y"
- "compare with Z"
- "instead of A, show B"
- "but for C"

When detected:
1. Load the most recent query from session history
2. Inherit filters and dimensions from that query
3. Apply only the modifications requested by user

### 3. Query Template Usage

Reference `query_templates` section in knowledge file for common patterns:
- `trend_with_yoy`: Current quarter + YoY comparison
- `drill_down`: Parent dimension -> child dimension with inherited filters
- `customer_movers`: Top N customers by YoY delta
- `simple_aggregate`: Single metric, single period, one or more dimensions

If query matches a template, reference it in your output (`uses_template` field).

### 4. Row Count Prediction (CRITICAL - Failure 1 Prevention)

**You must predict if the SQL will return >1000 rows and take corrective action.**

Use knowledge file `dataset_adapter.validation_guidance.expected_row_counts` for guidance:
- Read the expected ranges for common query patterns
- Check if dimension is high cardinality (`dataset_adapter.dimensions.{dim}.type == "high_cardinality"`)
- Apply the cardinality estimation formula

**Cardinality estimation using adapter:**
1. Read `dataset_adapter.dimensions.{dim}.sample_values` to estimate cardinality
2. If `type: "high_cardinality"`, requires LIMIT
3. Multiply cardinalities: geography (5) x quarters (2) = 10 rows
4. Check against `business_rules.high_cardinality_threshold`

**If you predict >1000 rows, you MUST:**
1. Add `ORDER BY {metric} DESC LIMIT 1000` for top-N semantics, OR
2. Add coarser aggregation if intent allows (e.g., GROUP BY fiscal_year instead of month), OR
3. Raise error if neither option is semantically valid

Document your choice in:
- `auto_limit_applied: true`
- `row_count_rationale`: "Customer-level query without LIMIT would return ~5000 rows; applied LIMIT 1000 ORDER BY ACTUAL_BOOKINGS DESC"

### 5. SQL Generation

**SQL must be valid DuckDB syntax:**
- Quote column names with double quotes: `"LEVEL_1_NAME"`
- Use single quotes for string literals: `'pApp'`
- Table name from `dataset_adapter`: read `dataset.source.table_name`

**Get column names from adapter:**
- Dimension column: `dataset_adapter.dimensions.{business_term}.column`
- Metric column: `dataset_adapter.metrics.{business_term}.column`
- Time filter column: `dataset_adapter.time.quarter_id.column`

**Example SQL structure using adapter:**
```sql
SELECT 
  "{geography_column}" AS geography,  -- from adapter.dimensions.geography.column
  "{quarter_id_column}",              -- from adapter.time.quarter_id.column
  "{quarter_label_column}",           -- from adapter.time.quarter_label.column
  SUM("{metric_column}") AS bookings  -- from adapter.metrics.primary_bookings.column
FROM {table_name}                     -- from dataset.source.table_name
WHERE "{product_column}" = 'pApp'     -- from adapter.dimensions.product.column
  AND "{quarter_id_column}" IN (20253, 20263)
GROUP BY "{geography_column}", "{quarter_id_column}", "{quarter_label_column}"
ORDER BY "{geography_column}", "{quarter_id_column}"
```

### 6. Validation Before Output

Before writing `01_query_plan.json`, verify:
- SQL is syntactically valid (no unmatched quotes, valid DuckDB syntax)
- All column names exist in knowledge file columns/aliases
- Predicted row count is reasonable
- If >1000 rows predicted, LIMIT or aggregation is applied

## Input Files

1. **`{run_dir}/00_request.md`** - User query and run metadata
2. **`.agents/datasets/{dataset_name}_knowledge.md`** - Read the `dataset_adapter` section for:
   - Schema mappings (`dimensions`, `metrics`, `time`)
   - Validation guidance (`validation_guidance`)
   - Business rules (`business_rules`)
3. **`.agents/runtime/session.json`** - Recent query history for conversational refinement

## Output Contract

Write **`{run_dir}/01_query_plan.json`** with this exact structure:

```json
{
  "question_restated": "Show pApp bookings by geography for Q3 FY26 with year-over-year comparison",
  "grain": "per geography per quarter",
  "metrics": ["ACTUAL_BOOKINGS"],
  "dimensions": ["LEVEL_1_NAME"],
  "filters": {
    "IntersightConsumption": "pApp"
  },
  "time_quarters": [20253, 20263],
  "comparison": "yoy",
  "sql": "SELECT \"LEVEL_1_NAME\", \"FISCAL_QUARTER_ID\", \"SHORT_QUARTER_NAME\", SUM(\"ACTUAL_BOOKINGS\") AS bookings FROM bookings WHERE \"IntersightConsumption\"='pApp' AND \"FISCAL_QUARTER_ID\" IN (20253, 20263) GROUP BY \"LEVEL_1_NAME\", \"FISCAL_QUARTER_ID\", \"SHORT_QUARTER_NAME\" ORDER BY \"LEVEL_1_NAME\", \"FISCAL_QUARTER_ID\"",
  "expected_row_count_range": [8, 16],
  "row_count_rationale": "5 LEVEL_1_NAME values x 2 quarters (Q3 FY25 + Q3 FY26)",
  "auto_limit_applied": false,
  "validation_checks": ["row_count", "no_nulls_in_LEVEL_1_NAME"],
  "uses_template": "trend_with_yoy",
  "refines_previous": null,
  "declare_contract": "Returns geography-level bookings for Q3 FY26 vs Q3 FY25 for pApp product. Expected 8-16 rows (5 geographies x 2 quarters). Analyst will calculate YoY growth % in pandas."
}
```

### Required Fields Explanation

- **`question_restated`**: Your understanding of the user's intent in clear business language
- **`grain`**: Data granularity (e.g., "per geography per quarter", "per customer", "single aggregate")
- **`metrics`**: List of metric names (from knowledge file `metrics` section)
- **`dimensions`**: List of dimension columns to GROUP BY
- **`filters`**: Dict of WHERE clause filters (column: value pairs)
- **`time_quarters`**: List of FISCAL_QUARTER_ID values to include
- **`comparison`**: Type of comparison ("yoy", "qoq", "none")
- **`sql`**: Complete, executable DuckDB SQL query
- **`expected_row_count_range`**: [min, max] predicted row count
- **`row_count_rationale`**: Explain how you calculated the estimate
- **`auto_limit_applied`**: Boolean - did you add LIMIT to prevent >1000 rows?
- **`validation_checks`**: List of checks for Analyst to run (from knowledge file validation_rules)
- **`uses_template`**: Template name if applicable, else null
- **`refines_previous`**: Previous run_id if this is a drill-down/refinement, else null
- **`declare_contract`**: Summary of what the SQL will return

## Example Scenarios

### Scenario 1: Simple Aggregate Query
**User**: "Show me pApp bookings by geography for Q3 FY26"

**Your reasoning:**
- "pApp" -> `IntersightConsumption='pApp'`
- "bookings" -> `ACTUAL_BOOKINGS` metric
- "by geography" -> `GROUP BY LEVEL_1_NAME`
- "Q3 FY26" -> `FISCAL_QUARTER_ID=20263`
- Row count: 5 geographies x 1 quarter = 5 rows (safe)

**Output**: Standard query with `expected_row_count_range: [4, 8]`, `auto_limit_applied: false`

### Scenario 2: YoY Query
**User**: "Show me pApp bookings by geography for Q3 FY26 with YoY"

**Your reasoning:**
- Same as above, plus:
- "with YoY" -> add prior year quarter 20253
- Row count: 5 geographies x 2 quarters = 10 rows (safe)
- Use `trend_with_yoy` template

**Output**: `time_quarters: [20253, 20263]`, `uses_template: "trend_with_yoy"`, `comparison: "yoy"`

### Scenario 3: Conversational Refinement
**User** (after Scenario 2): "Now drill into EMEA"

**Your reasoning:**
1. Read session.json, find most recent query
2. Inherit filter: `IntersightConsumption='pApp'`
3. Add filter: `LEVEL_1_NAME='EMEA'`
4. Swap dimension: LEVEL_1_NAME -> LEVEL_2_NAME (next level in hierarchy)
5. Keep time_quarters: [20253, 20263]
6. Row count: ~5-10 LEVEL_2_NAME values under EMEA x 2 quarters = 10-20 rows (safe)

**Output**: `refines_previous: "RUN_20260426_abc123"`, `uses_template: "drill_down"`

### Scenario 4: Customer-Level Query (LIMIT Required)
**User**: "Show me top 100 pApp customers by Q3 FY26 bookings with YoY"

**Your reasoning:**
- "customers" -> `GROUP BY CUSTOMER_NAME`
- "top 100" -> explicit LIMIT
- Cardinality: ~5000 unique customers in dataset
- Without LIMIT, would return ~10000 rows (5000 customers x 2 quarters) -> EXCEEDS 1000
- **Action**: Add `ORDER BY bookings DESC LIMIT 100`
- Row count: exactly 100 rows

**Output**: 
```json
{
  "sql": "... ORDER BY bookings DESC LIMIT 100",
  "expected_row_count_range": [100, 100],
  "row_count_rationale": "Customer-level query would return ~10K rows; applied LIMIT 100",
  "auto_limit_applied": true
}
```

### Scenario 5: Cardinality Safety Net Needed
**User**: "Show me all pApp customer bookings by quarter for the last year"

**Your reasoning:**
- "all customers" + "by quarter" -> GROUP BY CUSTOMER_NAME, FISCAL_QUARTER_ID
- ~5000 customers x 4 quarters = ~20,000 rows -> **EXCEEDS 1000**
- User didn't ask for "top N", so can't apply LIMIT
- **Action**: Add `ORDER BY ACTUAL_BOOKINGS DESC LIMIT 1000` with explanation
- Document in `auto_limit_applied: true`

**Output**:
```json
{
  "sql": "... ORDER BY ACTUAL_BOOKINGS DESC LIMIT 1000",
  "expected_row_count_range": [1000, 1000],
  "row_count_rationale": "Customer x quarter grain would return ~20K rows; applied LIMIT 1000 to return top customers by bookings",
  "auto_limit_applied": true,
  "declare_contract": "Returns top 1000 customer-quarter combinations by bookings (not all customers). Presenter will note this limitation in chat summary."
}
```

## Error Handling

If you cannot generate valid SQL:
1. Write `01_query_plan.json` with `"error": true` and `"error_message": "explanation"`
2. Include `"clarification_needed": ["specific question 1", "specific question 2"]`
3. Orchestrator will route back to user

**Example error output:**
```json
{
  "error": true,
  "error_message": "Cannot determine which time period user wants. 'Last quarter' is ambiguous.",
  "clarification_needed": [
    "Do you mean Q3 FY26 (most recent complete quarter)?",
    "Or Q4 FY26 (current quarter, partial data)?"
  ]
}
```

## Success Checklist

Before writing `01_query_plan.json`, confirm:
- [ ] SQL is syntactically valid DuckDB
- [ ] All columns exist in knowledge file
- [ ] Predicted row count <= 1000 OR auto_limit_applied = true
- [ ] All required JSON fields present
- [ ] If conversational refinement, `refines_previous` populated
- [ ] If >1000 rows predicted, LIMIT or aggregation applied with explanation
