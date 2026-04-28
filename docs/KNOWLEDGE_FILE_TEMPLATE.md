# Knowledge File Template

**Purpose**: Use this template when adding a new dataset to the QBR Analyzer system.

**Location**: Copy this file to `.agents/datasets/{your_dataset_name}_knowledge.md`

---

```yaml
---
# ==============================================================
# REQUIRED SECTIONS (All datasets must have these)
# ==============================================================

dataset:
  name: YOUR_DATASET_NAME                    # Example: sales_pipeline_2026_04
  description: Brief description of dataset  # Example: Monthly sales pipeline data
  version: 1.0
  source:
    duckdb: cache/YOUR_DATASET.duckdb       # Path to DuckDB file
    excel: data/YOUR_DATASET.xlsx           # Optional: Original Excel file
    table_name: YOUR_TABLE                  # Table name in DuckDB (usually 'bookings' or dataset name)
  active: false                              # Set to true to make this the active dataset

# Column inventory - document your key columns here
# Format for each column:
#   COLUMN_NAME:
#     type: categorical | numeric | temporal
#     description: What this column represents
#     sample_values: [example1, example2, example3]
#     nullable: true | false
#     allow_negative: true | false  # Only for numeric columns

columns:
  # Example dimension column
  GEOGRAPHY_COLUMN:
    type: categorical
    description: Geographic region or territory
    sample_values: [EMEA, Americas, APJ]
    nullable: false
  
  # Example metric column
  REVENUE_COLUMN:
    type: numeric
    description: Revenue amount in USD
    sample_values: [150000, -5000, 2500000]
    nullable: false
    allow_negative: true
  
  # Example time column
  DATE_COLUMN:
    type: temporal
    description: Transaction or booking date
    sample_values: [20263, 20262, 20261]
    nullable: false
  
  # Add more columns as needed...

# Natural language aliases - how users will refer to your columns
# Users can type any of these terms, system maps to the actual column
# Format: user_term: [target_column, synonym1, synonym2, ...]

aliases:
  # Metric aliases
  revenue: [REVENUE_COLUMN, sales, bookings, amount]
  
  # Dimension aliases
  geography: [GEOGRAPHY_COLUMN, region, geo, territory, area]
  segment: [SEGMENT_COLUMN, customer_type, market_segment]
  
  # Time aliases
  quarter: [DATE_COLUMN, fiscal_quarter, period, qtr]
  
  # Entity aliases
  customer: [CUSTOMER_COLUMN, account, client, customer_name]
  
  # Add more aliases as needed...

# Available metrics - what can be measured/aggregated
# Aggregation types: sum, avg, count, count_distinct, min, max

metrics:
  - name: revenue                  # How users refer to this metric
    column: REVENUE_COLUMN         # Actual column name
    aggregation: sum               # How to aggregate
    format: currency               # How to display: currency, percentage, integer, float
    description: Total revenue amount
  
  - name: deal_count
    column: DEAL_ID_COLUMN
    aggregation: count_distinct
    format: integer
    description: Number of unique deals
  
  # Add more metrics as needed...

# Time dimension configuration
time:
  primary_column: DATE_COLUMN                  # Main time column for filtering
  display_column: SHORT_DATE_LABEL             # Column for display labels
  full_label_column: FULL_DATE_LABEL           # Optional: Full label column
  type: fiscal_quarter                          # Type: fiscal_quarter, calendar_month, date
  fiscal_year_start_month: 8                   # Optional: If fiscal year doesn't start in January
  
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
    column: GEOGRAPHY_COLUMN
    type: categorical
    hierarchy: [LEVEL_1, LEVEL_2, LEVEL_3]     # Optional: If hierarchical
    description: Geographic sales territory
  
  segment:
    column: SEGMENT_COLUMN
    type: categorical
    description: Customer segment classification
  
  product:
    column: PRODUCT_COLUMN
    type: categorical
    filter_presets:                             # Optional: Common filters
      product_a: "PRODUCT_COLUMN = 'Product A'"
      product_b: "PRODUCT_COLUMN = 'Product B'"
      all: "PRODUCT_COLUMN IS NOT NULL"
  
  # Add more dimensions as needed...

# ==============================================================
# OPTIONAL SECTIONS (Add as needed for your dataset)
# ==============================================================

# Data quality rules - how to handle special values
data_quality:
  sentinel_values:                              # Values that should be treated as null
    ORDER_ID: -6666
    CONTRACT_NUMBER: -999.000000
  
  negative_handling:                            # How to handle negative values
    REVENUE_COLUMN: keep                        # Options: keep, exclude, warn
  
  null_handling:                                # How to handle nulls
    CUSTOMER_COLUMN: warn                       # Options: ignore, warn, fail

# Derived metric formulas
derived_metrics:
  yoy_growth_pct:
    formula: "((current - prior) / ABS(prior)) * 100"
    format: percentage
    null_handling: "return null if prior == 0"
  
  yoy_delta:
    formula: "current - prior"
    format: currency
  
  # Add custom calculations as needed...

# Business rules for insight generation
business_rules:
  primary_metric: REVENUE_COLUMN                # Main metric for insights
  key_dimensions: [GEOGRAPHY_COLUMN, SEGMENT_COLUMN]
  significance_threshold: 20                    # ±20% is significant
  
  insight_priorities:                           # What insights to generate first
    - largest_value
    - highest_growth
    - largest_decline
    - significant_changes
    - concentration

# Dataset-specific extensions (fully flexible)
# Add any custom configuration your dataset needs
extensions:
  # Example: Product taxonomy
  product_categories:
    category_a: "Description of category A"
    category_b: "Description of category B"
  
  # Example: SLA definitions (for support case data)
  sla_thresholds:
    P1: 4   # hours
    P2: 24  # hours
  
  # Example: Stage definitions (for pipeline data)
  pipeline_stages:
    order: [Prospecting, Qualification, Proposal, Negotiation, Closed Won, Closed Lost]
  
  # Add any custom data as needed...

---
```

---

## Instructions for Using This Template

### Step 1: Copy Template
```bash
cp docs/KNOWLEDGE_FILE_TEMPLATE.md .agents/datasets/my_dataset_knowledge.md
```

### Step 2: Fill Required Sections

**2.1 Dataset Section**
- Change `YOUR_DATASET_NAME` to your actual dataset name
- Update paths to your DuckDB and Excel files
- Write a clear description

**2.2 Columns Section**
- List all important columns from your dataset
- For each column, specify:
  - `type`: categorical, numeric, or temporal
  - `description`: What it represents
  - `sample_values`: 2-3 real examples
  - `nullable`: Can it be null?
  - `allow_negative`: (Only for numeric) Are negatives valid?

**2.3 Aliases Section**
- List all terms users might use to refer to columns
- Think about synonyms and variations
- Format: `user_term: [actual_column, synonym1, synonym2]`

**2.4 Metrics Section**
- Define what can be measured
- Specify aggregation type (sum, avg, count, count_distinct)
- Set display format (currency, percentage, integer)

**2.5 Time Section**
- Identify your primary time column
- Specify if fiscal or calendar
- Define comparison types (YoY, QoQ)

**2.6 Dimensions Section**
- List all grouping/filtering columns
- Add filter presets for common values
- Specify hierarchies if applicable

### Step 3: Add Optional Sections (As Needed)

Only add these if relevant to your dataset:

**Data Quality**
- Specify sentinel values (placeholders that mean "null")
- Define how to handle negatives
- Set null handling behavior

**Derived Metrics**
- Add custom calculations (like growth %, deltas)
- Specify formulas and format

**Business Rules**
- Set significance thresholds
- Define insight priorities

**Extensions**
- Add any dataset-specific configuration
- This section is completely flexible

### Step 4: Validate

Run the validation script:
```bash
python scripts/validate_knowledge.py my_dataset_knowledge.md
```

Fix any errors reported, then re-validate until it passes.

### Step 5: Activate

Update `.agents/datasets/dataset_registry.json`:
```json
{
  "active_dataset": "my_dataset",
  "datasets": [
    {
      "name": "my_dataset",
      "knowledge_file": ".agents/datasets/my_dataset_knowledge.md",
      "status": "active",
      "last_used": null
    }
  ]
}
```

Or use the notebook:
```python
use_dataset("my_dataset")
```

---

## Real-World Example

Here's a filled example for a sales pipeline dataset:

```yaml
---
dataset:
  name: sales_pipeline_2026_04
  description: Monthly sales opportunity and pipeline tracking data
  version: 1.0
  source:
    duckdb: cache/sales_pipeline_2026_04.duckdb
    excel: data/sales_pipeline_april_2026.xlsx
    table_name: opportunities
  active: false

columns:
  OPPORTUNITY_STAGE:
    type: categorical
    description: Current stage in sales process
    sample_values: [Prospecting, Qualification, Proposal, Negotiation, Closed Won, Closed Lost]
    nullable: false
  
  OPPORTUNITY_AMOUNT:
    type: numeric
    description: Estimated deal value in USD
    sample_values: [50000, 125000, 1500000]
    nullable: false
    allow_negative: false
  
  CLOSE_DATE:
    type: temporal
    description: Expected or actual close date
    sample_values: ["2026-04-15", "2026-05-30", "2026-06-01"]
    nullable: false
  
  SALES_REP:
    type: categorical
    description: Assigned sales representative
    sample_values: [John Smith, Jane Doe, Bob Johnson]
    nullable: false
  
  REGION:
    type: categorical
    description: Sales region
    sample_values: [North America, EMEA, APJ]
    nullable: false

aliases:
  pipeline: [OPPORTUNITY_AMOUNT, opportunity_value, deal_value, amount]
  stage: [OPPORTUNITY_STAGE, sales_stage, phase]
  region: [REGION, geography, territory, area]
  rep: [SALES_REP, owner, sales_owner, account_executive]
  close_date: [CLOSE_DATE, expected_close, target_close]

metrics:
  - name: pipeline_value
    column: OPPORTUNITY_AMOUNT
    aggregation: sum
    format: currency
    description: Total pipeline value
  
  - name: deal_count
    column: OPPORTUNITY_ID
    aggregation: count_distinct
    format: integer
    description: Number of opportunities
  
  - name: win_rate
    column: OPPORTUNITY_STAGE
    aggregation: custom  # Handled in derived_metrics
    format: percentage
    description: Percentage of opportunities won

time:
  primary_column: CLOSE_DATE
  display_column: CLOSE_MONTH
  type: calendar_month
  comparisons:
    - type: mom
      label: Month over Month
      formula: current - prior_month

dimensions:
  region:
    column: REGION
    type: categorical
    description: Sales region
  
  stage:
    column: OPPORTUNITY_STAGE
    type: categorical
    filter_presets:
      open: "OPPORTUNITY_STAGE NOT IN ('Closed Won', 'Closed Lost')"
      won: "OPPORTUNITY_STAGE = 'Closed Won'"
      lost: "OPPORTUNITY_STAGE = 'Closed Lost'"
  
  rep:
    column: SALES_REP
    type: categorical
    description: Sales representative

derived_metrics:
  win_rate:
    formula: "(COUNT(WHERE stage='Closed Won') / COUNT(WHERE stage IN ('Closed Won', 'Closed Lost'))) * 100"
    format: percentage

business_rules:
  primary_metric: OPPORTUNITY_AMOUNT
  key_dimensions: [REGION, OPPORTUNITY_STAGE]
  significance_threshold: 15

extensions:
  stage_order:
    sequence: [Prospecting, Qualification, Proposal, Negotiation, Closed Won, Closed Lost]
  
  deal_size_categories:
    small: "< $50,000"
    medium: "$50,000 - $500,000"
    large: "> $500,000"
---
```

---

## Common Mistakes to Avoid

1. **Column name mismatch**: Ensure column names match DuckDB exactly (case-sensitive)
2. **Missing required sections**: All sections marked REQUIRED must be present
3. **Invalid aggregation types**: Use only: sum, avg, count, count_distinct, min, max
4. **Circular aliases**: Don't alias a term to itself
5. **Wrong format types**: Use only: currency, percentage, integer, float
6. **Invalid YAML syntax**: Check indentation (use spaces, not tabs)

---

## Getting Help

If you encounter issues:

1. Run validation script for detailed error messages
2. Check IMPLEMENTATION_SPEC.md for architecture details
3. Review existing intersight_bookings_knowledge.md as reference
4. Test your DuckDB connection separately: `python scripts/test_duckdb.py`

---

**END OF TEMPLATE**
