---
dataset:
  name: intersight_bookings_2026-04-24
  description: Intersight product bookings data for QBR analysis
  version: "1.0"
  source:
    duckdb: cache/intersight_bookings_2026-04-24.duckdb
    excel: data/intersight_bookings_2026-04-24.xlsx
    table_name: bookings
  active: false

dataset_adapter:
  version: "1.0"
  description: "Declarative adapter for LLM agents to understand and work with this dataset"
  
  # Schema Mappings - How business concepts map to database columns
  dimensions:
    geography:
      column: "LEVEL_1_NAME"
      type: "categorical"
      hierarchy: ["LEVEL_1_NAME", "LEVEL_2_NAME", "LEVEL_3_NAME", "LEVEL_4_NAME"]
      hierarchy_labels: ["geography", "sub-region", "area", "territory"]
      sample_values: ["Americas", "EMEA", "APJC"]
      description: "Top-level geographic sales region"
    
    segment:
      column: "SCMS_NAME"
      type: "categorical"
      sample_values: ["Enterprise", "Commercial", "Public Sector", "Service Provider"]
      description: "Customer market segment"
    
    product:
      column: "IntersightConsumption"
      type: "categorical"
      sample_values: ["pApp", "vApp", "SaaS", "Misc"]
      description: "Intersight consumption model/product type"
    
    customer:
      column: "CUSTOMER_NAME"
      type: "high_cardinality"
      description: "Customer name (5000+ unique values, use with LIMIT)"
  
  metrics:
    primary_bookings:
      column: "ACTUAL_BOOKINGS"
      aggregation: "SUM"
      type: "currency"
      format: "millions"
      decimals: 1
      description: "Primary revenue metric for analysis"
    
    quantity:
      column: "QUANTITY"
      aggregation: "SUM"
      type: "numeric"
      description: "Unit quantity"
  
  time:
    quarter_id:
      column: "FISCAL_QUARTER_ID"
      type: "identifier"
      format: "YYYYQ"
      sample_values: [20253, 20261, 20263]
      description: "Fiscal quarter ID (primary time filter)"
    
    quarter_label:
      column: "SHORT_QUARTER_NAME"
      type: "display"
      format: "Q# 'YY"
      sample_values: ["Q3 '26", "Q1 '26"]
      description: "Human-readable quarter label"
    
    fiscal_year_offset: -1
    description: "FY26 Q3 occurs in calendar year 2025"
  
  # Insight Generation Patterns - LLM reads these to generate code
  insight_patterns:
    top_performer:
      when: "single_period_aggregate"
      description: "Identify the dimension value with highest metric value"
      steps:
        - "Find row with MAX({metric_column})"
        - "Calculate percentage of total: (value / sum_all) * 100"
        - "Format with appropriate currency/number formatting"
      output_format: "{dimension_value} leads with {formatted_value} ({percentage}% of total)"
      citation_requirements:
        primary_value: "Exact numeric value from the row"
        metric: "Column name used (e.g., ACTUAL_BOOKINGS)"
        filter_to_reproduce: "WHERE clause to get this exact row"
        comparison_value: "Total across all rows"
        comparison_meaning: "Description of what total represents"
      emoji: "🌍"
    
    growth_leader:
      when: "yoy_comparison"
      description: "Identify dimension with highest year-over-year growth"
      steps:
        - "Calculate YoY delta: current - prior"
        - "Calculate YoY growth %: (delta / prior) * 100"
        - "Find row with MAX(yoy_growth_pct)"
      output_format: "{dimension_value} grew +{growth_pct}% YoY (${delta_millions}M increase)"
      citation_requirements:
        primary_value: "YoY growth percentage"
        comparison_value: "Prior year baseline value"
      emoji: "📈"
    
    decline_alert:
      when: "yoy_comparison"
      description: "Identify dimension with largest decline"
      steps:
        - "Find row with MIN(yoy_growth_pct) where yoy_growth_pct < 0"
      output_format: "{dimension_value} declined -{abs_growth_pct}% YoY (${abs_delta_millions}M decrease)"
      emoji: "⚠️"
    
    concentration:
      when: "single_period_aggregate"
      description: "Calculate how much of total is in top N values"
      steps:
        - "Take top N rows by metric (usually N=2 or N=3)"
        - "Sum their values"
        - "Calculate percentage of grand total"
      output_format: "Top {N} {dimension_type}s account for {percentage}% of total"
      emoji: "⭐"
    
    significant_changes:
      when: "yoy_comparison"
      description: "Count how many values changed significantly"
      steps:
        - "Count rows where ABS(yoy_growth_pct) > {significance_threshold}"
        - "Report count and threshold"
      output_format: "{count} of {total} {dimension_type}s show significant change (>±{threshold}%)"
      emoji: "⚠️"
  
  # Business Rules - Constants and thresholds
  business_rules:
    significance_threshold: 20
    description: "YoY change of ±20% is considered significant"
    
    top_n_default: 2
    description: "Default N for 'top N' calculations"
    
    currency_symbol: "$"
    currency_unit: "millions"
    currency_decimals: 1
    
    high_cardinality_threshold: 1000
    description: "Dimensions with >1000 unique values require LIMIT"
  
  # Validation Guidance - LLM uses these to verify results
  validation_guidance:
    expected_row_counts:
      by_geography: {min: 3, max: 5, rationale: "3-5 LEVEL_1_NAME values"}
      by_segment: {min: 4, max: 12, rationale: "4-12 SCMS_NAME segments"}
      by_geography_segment: {min: 12, max: 50, rationale: "3-5 geographies x 4-12 segments"}
      by_customer: {requires_limit: true, rationale: "5000+ customers, must use TOP N"}
      by_quarter_single: {min: 1, max: 1, rationale: "Single quarter aggregate"}
      by_quarter_multi: {multiplier: "quarters", rationale: "Row count = base dimensions * number of quarters"}
    
    reconciliation_checks:
      pApp_total_Q3FY26:
        description: "Sanity check for pApp Q3 FY26 queries"
        sql: "SELECT SUM(ACTUAL_BOOKINGS) FROM bookings WHERE IntersightConsumption='pApp' AND FISCAL_QUARTER_ID=20263"
        expected_range_usd: {min: 3000000, max: 4000000}
        use_when: "Query filters on pApp and FISCAL_QUARTER_ID=20263"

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

aliases:
  bookings: [ACTUAL_BOOKINGS, revenue, sales, booking]
  geography: [LEVEL_1_NAME, region, geo, area, territory]
  segment: [SCMS_NAME, customer_type, customer_segment, market]
  quarter: [FISCAL_QUARTER_ID, fiscal_quarter, period, qtr]
  customer: [CUSTOMER_NAME, account, client, customer_name]
  partner: [PARTNER_NAME, reseller, distributor, channel]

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

time:
  primary_column: FISCAL_QUARTER_ID
  display_column: SHORT_QUARTER_NAME
  full_label_column: QUARTER
  type: fiscal_quarter
  fiscal_year_start_month: 8

  comparisons:
    - type: yoy
      label: Year over Year
      formula: current - prior_year
    - type: qoq
      label: Quarter over Quarter
      formula: current - prior_quarter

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
      pApp: "\"IntersightConsumption\" = 'pApp'"
      SaaS: "\"IntersightConsumption\" = 'SaaS'"
      All: "\"IntersightConsumption\" IS NOT NULL"

data_quality:
  sentinel_values:
    ORDER_LINE_NUMBER: -6666
    CONTRACT_NUMBER: -999.000000

  negative_handling:
    ACTUAL_BOOKINGS: keep

  null_handling:
    CUSTOMER_NAME: warn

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

business_rules:
  primary_metric: ACTUAL_BOOKINGS
  key_dimensions: [LEVEL_1_NAME, SCMS_NAME]
  significance_threshold: 20

  insight_priorities:
    - largest_value
    - highest_growth
    - largest_decline
    - significant_changes
    - concentration

extensions:
  product_taxonomy:
    pApp: "Private Appliance"
    SaaS: "Software as a Service"

  fiscal_calendar:
    fy26_q3: [20263, "Q3 '26"]
    fy26_q2: [20262, "Q2 '26"]
---

# Intersight Bookings Workbook Knowledge File

## Workbook Snapshot

- Source file: `/Users/abhijeetsinghx2/Documents/Appliance QBR/Q3FY26/intersight_bookings_2026-04-24.xlsx`
- Sheet analyzed: `Bookings`
- Worksheet dimension: `A1:DU455994`
- Approximate row count from worksheet metadata: `455,994` rows including header
- Sample scan used for glossary examples: first `5,000` rows or until every column had a non-empty example
- Column count: `125`
- Row grain hypothesis: one booking line item / order line level commercial record, with customer, partner, contract, fiscal, segmentation, and financial measures attached.

## Initial Observations

- The sheet is a denormalized fact table: identifiers, customer hierarchy, partner data, fiscal calendar fields, product tags, and commercial metrics are all present on each row.
- Several date-like columns are stored as raw Excel serials rather than rendered dates in the XML.
- Some sampled contract/date-related fields contain placeholder-looking values such as `-999.000000` or large negative serial-like numbers. These should be treated carefully before analysis.
- Sales rep and email fields appear anonymized or hashed in the raw extract.
- Intersight-specific tags are concentrated in columns `DF:DJ`, while monetary metrics are concentrated in `DK:DU`.

## Column Glossary

| Col | Header | Category | Inferred Type | Sample Value | Working Interpretation | Notes |
|---|---|---|---|---|---|---|
| A | PRODUCT_FAMILY | Product Catalog | Dimension | DCMSAAS | Broad product family classification for the booked line item. | Appears to identify the broad Cisco product family for the line item. |
| B | ENTERPRISE_SKU_PRODUCT_KEY | Product Catalog | Identifier | 20185425 | System key for enterprise sku product. |  |
| C | ENTERPRISE_SKU | Product Catalog | Dimension | DC-MGT-ADOPT-BAS | Commercial SKU booked on the line item. |  |
| D | PRODUCT_NAME | Product Catalog | Dimension | DC-MGT-ADOPT-BAS | Human-readable product/SKU label. |  |
| E | PRODUCT_DESCRIPTION | Product Catalog | Dimension | Intersight - Virtual adopt session http//cs.co/requestCSS | Description field for product. |  |
| F | TECHNOLOGY_GROUP | Product Catalog | Dimension | CSPTG | Internal technology grouping for the offer. | Technology grouping code; business-owned taxonomy. |
| G | DEAL_ID | Deal / Order Identifiers | Identifier | 82173688 | Deal identifier tying the row back to the selling motion. |  |
| H | ORDER_NUMBER | Deal / Order Identifiers | Identifier | 1019219169 | Commercial order number. |  |
| I | SALES_ORDER_KEY | Deal / Order Identifiers | Identifier | 63687225 | System key for the sales order. |  |
| J | WEB_ORDER_ID | Deal / Order Identifiers | Identifier | 11000718737 | Identifier for web order. |  |
| K | ORDER_LINE_NUMBER | Deal / Order Identifiers | Identifier | -6666 | Order-line identifier inside the order. | Sample value `-6666` suggests a non-standard or synthetic order-line placeholder in some records. |
| L | CUSTOMER_NAME | Customer / Account Hierarchy | Dimension | HANSGROHE AG | Name/label for customer. |  |
| M | GLOBAL_ULTIMATE_NAME | Customer / Account Hierarchy | Dimension | MASCO | Name/label for global ultimate. |  |
| N | END_CUSTOMER_NAME | Customer / Account Hierarchy | Dimension | HANSGROHE AG | Name/label for end customer. |  |
| O | END_GLOBAL_ULTIMATE_NAME | Customer / Account Hierarchy | Dimension | MASCO | Name/label for end global ultimate. |  |
| P | CAV_ACCOUNT_NAME | Customer / Account Hierarchy | Dimension | MASCO | Name/label for cav account. |  |
| Q | CAV_BUSINESS_UNIT_NAME | Customer / Account Hierarchy | Dimension | MASCO DE | Name/label for cav business unit. |  |
| R | CUSTOMER_KEY | Customer / Account Hierarchy | Identifier | 4247623 | System key for customer. |  |
| S | GLOBAL_ULTIMATE_KEY | Customer / Account Hierarchy | Identifier | 318868689 | System key for global ultimate. |  |
| T | END_CUSTOMER_KEY | Customer / Account Hierarchy | Identifier | 4247623 | System key for end customer. |  |
| U | END_GLOBAL_ULTIMATE_KEY | Customer / Account Hierarchy | Identifier | 318868689 | System key for end global ultimate. |  |
| V | CAV_ACCOUNT_KEY | Customer / Account Hierarchy | Identifier | 479892 | System key for cav account. |  |
| W | CAV_BUSINESS_UNIT_KEY | Customer / Account Hierarchy | Identifier | 1285044 | System key for cav business unit. |  |
| X | LEVEL_1_NAME | Sales Hierarchy / Coverage | Dimension | EMEA | Name/label for level 1. |  |
| Y | LEVEL_2_NAME | Sales Hierarchy / Coverage | Dimension | EMEA__GERMANY | Name/label for level 2. |  |
| Z | LEVEL_3_NAME | Sales Hierarchy / Coverage | Dimension | PRIVATE_SEGMENT_DEU | Name/label for level 3. |  |
| AA | LEVEL_4_NAME | Sales Hierarchy / Coverage | Dimension | PRIVATE_DEU_SOUTHWEST | Name/label for level 4. |  |
| AB | LEVEL_5_NAME | Sales Hierarchy / Coverage | Dimension | PRIVATE_DEU_SOUTHWEST_L5 | Name/label for level 5. |  |
| AC | LEVEL_6_NAME | Sales Hierarchy / Coverage | Dimension | CSL_DEU_SWEST_AM3 | Name/label for level 6. |  |
| AD | SALES_HIERARCHY_LEVEL | Sales Hierarchy / Coverage | Dimension | 6 | Operational field; business definition should be confirmed with the source owner. | Likely indicates which sales-hierarchy depth is populated on the row. |
| AE | SALES_HIERARCHY_KEY | Sales Hierarchy / Coverage | Identifier | 205435117 | System key for sales hierarchy. |  |
| AF | CX_REGION_NAME | Sales Hierarchy / Coverage | Dimension | CX-EMEA | Name/label for cx region. |  |
| AG | CX_THEATRE_NAME | Sales Hierarchy / Coverage | Dimension | CX-EMEA-Germany | Name/label for cx theatre. |  |
| AH | CX_OPERATIONS_NAME | Sales Hierarchy / Coverage | Dimension | CX-EMEA-Germany-CX Lead_Allocated | Name/label for cx operations. |  |
| AI | SALES_REPRESENTATIVE_NAME | Sales Hierarchy / Coverage | Dimension | 0AEF8F19368F494599AD16A71AFAA05AC1C51BA3852F12404677AC9BB06995F9 | Name/label for sales representative. | Likely anonymized or hashed sales rep identifier rather than a readable name. |
| AJ | EMAIL_ADDRESS | Sales Hierarchy / Coverage | Dimension | D8EE4F7921B1996388ADA2884B2B5BCD44BAF3FD3A1B9E216FDD7CCC97DF27C7 | Operational field; business definition should be confirmed with the source owner. | Looks hashed/anonymized; not directly human-readable email. |
| AK | PARTNER_SITE_PARTY_KEY | Partner / Bill-To | Identifier | 241286334 | System key for partner site party. |  |
| AL | PARTNER_NAME | Partner / Bill-To | Dimension | SVA SYSTEM VERTRIEB ALEXANDER GMBH | Name/label for partner. |  |
| AM | PARTNER_TIER | Partner / Bill-To | Dimension | 1-TIER | Operational field; business definition should be confirmed with the source owner. |  |
| AN | CERTIFICATION_DESCRIPTION | Partner / Bill-To | Dimension | Legacy Gold Integrator | Description field for certification. |  |
| AO | BILL_TO_ERP_WIPS_CUSTOMER_NAME | Partner / Bill-To | Dimension | WESTCON GROUP NETHERLANDS B V | Name/label for bill to erp wips customer. |  |
| AP | ERP_END_CUSTOMER_CUSTOMER_KEY | Partner / Bill-To | Identifier | 69792627 | System key for erp end customer customer. |  |
| AQ | SERVICE_CONTRACT_START_DATE | Contract / Term Dates | Date | 46057 | Contract start date from the source record. | Excel serial date in the raw file; some rows show placeholder values. Example raw sample `46057` maps to `2026-02-04`. |
| AR | SERVICE_CONTRACT_END_DATE | Contract / Term Dates | Date | 46419 | Contract end date from the source record. | Excel serial date in the raw file; some rows show placeholder values. Example raw sample `46419` maps to `2027-02-01`. |
| AS | ENRICHED_SERVICE_CONTRACT_START_DATE | Contract / Term Dates | Date | 46055 | Normalized or backfilled contract start date. | Excel serial date in the raw file; likely cleaned or backfilled contract start date. Example raw sample `46055` maps to `2026-02-02`. |
| AT | ENRICHED_SERVICE_CONTRACT_END_DATE | Contract / Term Dates | Date | 46419 | Normalized or backfilled contract end date. | Excel serial date in the raw file; likely cleaned or backfilled contract end date. Example raw sample `46419` maps to `2027-02-01`. |
| AU | CONTRACT_NUMBER | Contract / Term Dates | Identifier | -999.000000 | Number or code for contract. | Contract number sometimes uses placeholder `-999.000000`. |
| AV | END_OF_SERVICE_CONTRACT_RENEWAL_DATE | Contract / Term Dates | Date | -81183.99116730064 | Renewal date used for end-of-service contract logic. | Some rows show negative serial-like values; likely missing/invalid renewal date placeholder. |
| AW | ENRICHED_CONTRACT_DURATION_IN_FISCAL_MONTHS | Contract / Term Dates | Time / quantity | 12 | Operational field; business definition should be confirmed with the source owner. | Fiscal-month duration version of the contract term. |
| AX | CONTRACT_DURATION | Contract / Term Dates | Dimension | 11.929 | Operational field; business definition should be confirmed with the source owner. | Contract duration appears numeric and may be expressed in years or normalized periods. |
| AY | CONTRACT_DURATION_CLASSIFICATION | Contract / Term Dates | Dimension | 1 YEAR | Operational field; business definition should be confirmed with the source owner. | Human-readable contract duration bucket. |
| AZ | FISCAL_DATE | Fiscal Calendar | Date | 46057 | Fiscal calendar date key for the booking row. | Excel serial fiscal date. Example raw sample `46057` maps to `2026-02-04`. |
| BA | CISCO_BOOKED_DATE | Fiscal Calendar | Date | 46057 | Booking date as recognized by Cisco. | Excel serial booked date. Example raw sample `46057` maps to `2026-02-04`. |
| BB | DATE_NAME | Fiscal Calendar | Dimension | Q3-M07(FEB)-D11 | Name/label for date. | Fiscal-day label combining quarter, month, and day code. |
| BC | YEAR | Fiscal Calendar | Time / quantity | 2026 | Operational field; business definition should be confirmed with the source owner. |  |
| BD | RENEWAL_TERM_IN_MONTHS | Fiscal Calendar | Time / quantity | 0 | Operational field; business definition should be confirmed with the source owner. | Renewal term in months for the booked motion. |
| BE | DISE_QUARTER_NAME | Fiscal Calendar | Time / quantity | Q3 | Name/label for dise quarter. | Quarter label from the DISE calendar taxonomy. |
| BF | FISCAL_QUARTER_ID | Fiscal Calendar | Identifier | 20263 | Identifier for fiscal quarter. | Fiscal quarter identifier, not a date. |
| BG | QUARTER | Fiscal Calendar | Time / quantity | 2026-Q3 | Operational field; business definition should be confirmed with the source owner. |  |
| BH | QUARTER_NAME | Fiscal Calendar | Time / quantity | Q3 | Name/label for quarter. |  |
| BI | SHORT_QUARTER_NAME | Fiscal Calendar | Time / quantity | Q3 '26 | Name/label for short quarter. |  |
| BJ | SHORT_MONTH_NAME | Fiscal Calendar | Time / quantity | FEB '26 | Name/label for short month. |  |
| BK | MONTH | Fiscal Calendar | Time / quantity | 2026-Q3-M07(FEB) | Operational field; business definition should be confirmed with the source owner. |  |
| BL | MONTH_NAME | Fiscal Calendar | Time / quantity | Q3-M07(FEB) | Name/label for month. |  |
| BM | WEEK | Fiscal Calendar | Time / quantity | 2026-Q3-M07(FEB)-W02 | Operational field; business definition should be confirmed with the source owner. |  |
| BN | WEEK_NAME | Fiscal Calendar | Time / quantity | Q3-M07(FEB)-W02 | Name/label for week. |  |
| BO | SHORT_WEEK_NAME | Fiscal Calendar | Time / quantity | W28 '26 | Name/label for short week. |  |
| BP | WEEK_OF_QUARTER | Fiscal Calendar | Time / quantity | 2 | Operational field; business definition should be confirmed with the source owner. |  |
| BQ | WEEK_OF_MONTH | Fiscal Calendar | Time / quantity | 2 | Operational field; business definition should be confirmed with the source owner. |  |
| BR | WEEK_OF_YEAR | Fiscal Calendar | Time / quantity | 28 | Operational field; business definition should be confirmed with the source owner. |  |
| BS | DAY_DATE | Fiscal Calendar | Date | -81183.99116730064 | Operational field; business definition should be confirmed with the source owner. | Raw values look like invalid negative serials in sampled rows; needs definition check. |
| BT | DAY_OF_QUARTER | Fiscal Calendar | Time / quantity | 11 | Operational field; business definition should be confirmed with the source owner. |  |
| BU | DAY_OF_MONTH | Fiscal Calendar | Time / quantity | 11 | Operational field; business definition should be confirmed with the source owner. |  |
| BV | TRANSACTION_TYPE | Transaction / Adjustment Attributes | Dimension | XAAS | High-level transaction family for the booking. | Transaction family. Sample shows `XAAS`. |
| BW | ADJUSTMENT_CODE | Transaction / Adjustment Attributes | Dimension | UNKNOWN | Operational field; business definition should be confirmed with the source owner. | Adjustment code from source system; often `UNKNOWN` in sample rows. |
| BX | ADJUSTMENT_TYPE | Transaction / Adjustment Attributes | Dimension | UNKNOWN | Operational field; business definition should be confirmed with the source owner. | Adjustment type from source system; often `UNKNOWN` in sample rows. |
| BY | ADJUSTMENT_DESCRIPTION | Transaction / Adjustment Attributes | Dimension | NOT APPLICABLE | Description field for adjustment. |  |
| BZ | DAYS_UNTIL | Transaction / Adjustment Attributes | Time / quantity | 0 | Operational field; business definition should be confirmed with the source owner. |  |
| CA | MONTHS_UNTIL | Transaction / Adjustment Attributes | Time / quantity | 0 | Operational field; business definition should be confirmed with the source owner. |  |
| CB | QUARTERS_UNTIL | Transaction / Adjustment Attributes | Time / quantity | 0 | Operational field; business definition should be confirmed with the source owner. |  |
| CC | YEARS_UNTIL | Transaction / Adjustment Attributes | Time / quantity | 0 | Operational field; business definition should be confirmed with the source owner. |  |
| CD | COVERAGE_LEVEL | Transaction / Adjustment Attributes | Time / quantity | 6 | Operational field; business definition should be confirmed with the source owner. |  |
| CE | AGE_IN_DAYS | Transaction / Adjustment Attributes | Time / quantity | 79 | Operational field; business definition should be confirmed with the source owner. |  |
| CF | AGE_IN_MONTHS | Transaction / Adjustment Attributes | Time / quantity | 2 | Operational field; business definition should be confirmed with the source owner. |  |
| CG | AGE_IN_QUARTERS | Transaction / Adjustment Attributes | Time / quantity | 0 | Operational field; business definition should be confirmed with the source owner. |  |
| CH | AGE_IN_YEARS | Transaction / Adjustment Attributes | Time / quantity | 0 | Operational field; business definition should be confirmed with the source owner. |  |
| CI | RESTATED_BOOKINGS_PERIOD_YORN | Transaction / Adjustment Attributes | Flag | Y | Y/N flag indicating whether restated bookings period applies. | Y/N flag for whether the booking belongs to the restated period logic. |
| CJ | ATTRIBUTION_CODE | Transaction / Adjustment Attributes | Dimension | STANDALONE | Operational field; business definition should be confirmed with the source owner. | Attribution logic for the booking, for example `STANDALONE`. |
| CK | ELA_YORN | Transaction / Adjustment Attributes | Flag | N | Y/N flag indicating whether ela applies. |  |
| CL | XCAT_YORN | Transaction / Adjustment Attributes | Flag | N | Y/N flag indicating whether xcat applies. |  |
| CM | REVENUE_TYPE | Transaction / Adjustment Attributes | Dimension | UNKNOWN | Revenue classification label. | Revenue classification label, not a numeric metric. |
| CN | ORDER_SOURCE | Transaction / Adjustment Attributes | Dimension | Commerce Workspace | Operational field; business definition should be confirmed with the source owner. |  |
| CO | BOOKINGS_PROCESS_DATE | Business / Offer Classification | Date | 46057 | Date the booking was processed in the downstream pipeline. | Processing date for the booking record in the pipeline. Example raw sample `46057` maps to `2026-02-04`. |
| CP | BUSINESS_UNIT | Business / Offer Classification | Dimension | CSPBU | Operational field; business definition should be confirmed with the source owner. |  |
| CQ | PRODUCT_TYPE | Business / Offer Classification | Dimension | APPSWIND | Product-type taxonomy used in reporting. |  |
| CR | PRODUCT_SUB_GROUP | Business / Offer Classification | Dimension | SOFTWARE | Product subgroup taxonomy used in reporting. |  |
| CS | ITEM_TYPE | Business / Offer Classification | Dimension | SOFTWARE | Item type classification. |  |
| CT | PRODUCT_CATEGORY | Business / Offer Classification | Dimension | Software | Higher-level product category label. |  |
| CU | MONETIZATION_TYPE | Business / Offer Classification | Dimension | Term | Commercial monetization construct. | Commercial monetization construct, for example `Term`. |
| CV | START_OF_WEEK_YORN | Period Flags / Market Segmentation / Geography | Flag | N | Y/N flag indicating whether start of week applies. |  |
| CW | START_OF_MONTH_YORN | Period Flags / Market Segmentation / Geography | Flag | N | Y/N flag indicating whether start of month applies. |  |
| CX | START_OF_QUARTER_YORN | Period Flags / Market Segmentation / Geography | Flag | N | Y/N flag indicating whether start of quarter applies. |  |
| CY | SCMS_NAME | Period Flags / Market Segmentation / Geography | Dimension | COMMERCIAL | Name/label for scms. | Sales coverage segment name. |
| CZ | TOP_VERTICAL_MARKET_NAME | Period Flags / Market Segmentation / Geography | Dimension | Manufacturing | Name/label for top vertical market. | Top-level vertical market. |
| DA | SUB_SCMS_NAME | Period Flags / Market Segmentation / Geography | Dimension | COM-SELECT | Name/label for sub scms. | Sub-segment under the broader SCMS classification. |
| DB | DETAIL_VERTICAL_MARKET_NAME | Period Flags / Market Segmentation / Geography | Dimension | Personal/Household Items | Name/label for detail vertical market. | Detailed vertical market label. |
| DC | SUB_VERTICAL_MARKET_NAME | Period Flags / Market Segmentation / Geography | Dimension | Consumer Products Manufacturing | Name/label for sub vertical market. | Sub-vertical market rollup. |
| DD | COUNTRY | Period Flags / Market Segmentation / Geography | Dimension | GERMANY | Operational field; business definition should be confirmed with the source owner. |  |
| DE | PRODUCT_BASE_PRICE_AMOUNT | Intersight Product Tagging | Metric | 0 | Price-related amount for product base price amount. |  |
| DF | IntersightR2F | Intersight Product Tagging | Dimension | Non-R2F | Operational field; business definition should be confirmed with the source owner. | R2F classification for the Intersight line item. |
| DG | IntersightLicenseTier | Intersight Product Tagging | Dimension | Misc | Operational field; business definition should be confirmed with the source owner. | Intersight license tier (for example Essentials). |
| DH | IntersightConsumption | Intersight Product Tagging | Dimension | Misc | Operational field; business definition should be confirmed with the source owner. | Consumption model tag such as SaaS or Misc. |
| DI | IntersightProduct | Intersight Product Tagging | Dimension | Misc | Operational field; business definition should be confirmed with the source owner. | Intersight product family tag such as Intersight Core. |
| DJ | IntersightEnterpriseAgreement | Intersight Product Tagging | Dimension | Non-EA | Operational field; business definition should be confirmed with the source owner. | Enterprise Agreement flag/tag. |
| DK | QUANTITY | Commercial Metrics | Time / quantity | 1 | Booked quantity on the line. | Booked quantity on the line item. |
| DL | LIST_PRICE | Commercial Metrics | Metric | 0 | List price amount for the line. |  |
| DM | ACTUAL_BOOKINGS | Commercial Metrics | Metric | 0 | Booked amount recognized as actual bookings. | Core bookings amount most likely used for official bookings reporting. |
| DN | COST | Commercial Metrics | Metric | 0 | Operational field; business definition should be confirmed with the source owner. |  |
| DO | ANNUALIZED_BOOKINGS | Commercial Metrics | Metric | 0 | Annualized bookings amount for normalized analysis. | Annualized bookings amount for normalized ARR-style analysis. |
| DP | MULTIYEAR_BOOKINGS | Commercial Metrics | Metric | 0 | Bookings amount attributable to multiyear term value. | Multi-year bookings amount retained separately from annualized view. |
| DQ | BASE_PRICE | Commercial Metrics | Metric | 0 | Base price amount for the line. |  |
| DR | ANNUALIZED_MONTHLY_RECURRING_REVENUE | Commercial Metrics | Metric | 0 | Annualized MRR-style measure. | Annualized MRR equivalent. |
| DS | TRANSACTIONAL_MONTHLY_RECURRING_REVENUE | Commercial Metrics | Metric | 0 | Transactional MRR-style measure. | Transactional MRR equivalent. |
| DT | QuantityAdj | Commercial Metrics | Dimension | 1 | Operational field; business definition should be confirmed with the source owner. | Adjusted quantity; appears to mirror or sign-correct quantity. |
| DU | QTY_IN_SUBS_MONTHS | Commercial Metrics | Time / quantity | 11.929 | Quantity expressed in subscription-month units. | Quantity multiplied by subscription months, useful for term-normalized analysis. |

## Suggested PM Analysis Angles

- Revenue view: `DM ACTUAL_BOOKINGS`, `DO ANNUALIZED_BOOKINGS`, `DP MULTIYEAR_BOOKINGS`, `DR ANNUALIZED_MONTHLY_RECURRING_REVENUE`, `DS TRANSACTIONAL_MONTHLY_RECURRING_REVENUE`.
- Product mix view: `DG IntersightLicenseTier`, `DH IntersightConsumption`, `DI IntersightProduct`, `DJ IntersightEnterpriseAgreement`, `CQ PRODUCT_TYPE`, `CR PRODUCT_SUB_GROUP`.
- Geo / segment view: `X:AC` sales hierarchy, `AF:AH` CX geography, `CY:DC` market and vertical segmentation, `DD COUNTRY`.
- Customer / partner view: `L:W` customer hierarchy, `AK:AO` partner and bill-to fields.
- Contract quality / term view: `AQ:AY`, `BD`, `DU`, plus quantity and price metrics in `DK:DU`.

## Semantic Query Lookup

Use this section as an intent-to-column routing layer when translating a
business question into the right fields. The column glossary above remains the
canonical source of truth for field-level semantics.

| Business Intent | Description | Question Examples | Primary Metrics | Primary Dimensions | Primary Date Fields | Recommended Grain | Required Filters | Fallback Columns | Do Not Use Without Confirmation | Cleaning Rules | Key Risks |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Bookings headline | Standard QBR bookings view for official topline performance, usually anchored on booked period and fiscal reporting. | "What were Q3FY26 bookings?", "Show weekly bookings trend for the quarter." | `ACTUAL_BOOKINGS` | `QUARTER`, `MONTH_NAME`, `WEEK_NAME`, `COUNTRY`, `LEVEL_1_NAME` | `FISCAL_DATE`, `DATE_NAME`, `QUARTER`, `MONTH`, `WEEK` | fiscal period, often quarter or week | fiscal scope; consider `RESTATED_BOOKINGS_PERIOD_YORN` if official reporting requires it | `CISCO_BOOKED_DATE`, `BOOKINGS_PROCESS_DATE` | `ANNUALIZED_BOOKINGS`, `MULTIYEAR_BOOKINGS` as substitutes for topline bookings | Convert Excel serial dates; review negative rows; treat sentinels as nulls where applicable | Whether restated rows define the official period; reversals/credits may affect totals |
| Revenue / recurring value | Focused on recurring-value style reporting rather than pure booked value. | "What is annualized revenue by segment?", "Show MRR-style trend by region." | `ANNUALIZED_MONTHLY_RECURRING_REVENUE`, `TRANSACTIONAL_MONTHLY_RECURRING_REVENUE` | `SCMS_NAME`, `COUNTRY`, `PARTNER_NAME`, `IntersightProduct` | `FISCAL_DATE`, `QUARTER`, `MONTH_NAME` | segment-period or product-period | fiscal scope and any segment/product filter | `ANNUALIZED_BOOKINGS` | `ACTUAL_BOOKINGS` as a revenue proxy | Convert Excel serial dates; validate units and signs | Revenue-style fields are not interchangeable with bookings fields |
| Annualized bookings | Normalized or ARR-style commercial view for term products, not the same as booked value. | "What are annualized bookings by license tier?", "Compare annualized bookings vs actual bookings." | `ANNUALIZED_BOOKINGS` | `IntersightLicenseTier`, `IntersightConsumption`, `PRODUCT_FAMILY` | `FISCAL_DATE`, `QUARTER` | product-period | fiscal scope | `ACTUAL_BOOKINGS`, `QTY_IN_SUBS_MONTHS` for context only | `MULTIYEAR_BOOKINGS` as a substitute | Convert Excel serial dates; handle negative rows carefully | Exact finance meaning must be confirmed before executive use |
| Multi-year mix | Isolates multiyear term value and long-duration commercial mix. | "How much of bookings were multiyear?", "Which partners drive multiyear value?" | `MULTIYEAR_BOOKINGS` | `PARTNER_NAME`, `PARTNER_TIER`, `CONTRACT_DURATION_CLASSIFICATION` | `FISCAL_DATE`, `QUARTER`, `ENRICHED_SERVICE_CONTRACT_END_DATE` | partner-period or duration bucket | fiscal scope; optionally term bucket | `ANNUALIZED_BOOKINGS`, `QTY_IN_SUBS_MONTHS` | `ACTUAL_BOOKINGS` as a multiyear proxy | Convert serial dates; treat `-999.000000` contract numbers as null | Metric meaning vs annualized bookings needs confirmation |
| Product mix | Product-family and offer-structure view for understanding what customers are buying. | "What is the product mix?", "Break bookings down by Intersight product and license tier." | `ACTUAL_BOOKINGS`, optionally `QUANTITY` | `IntersightProduct`, `IntersightLicenseTier`, `IntersightConsumption`, `PRODUCT_FAMILY`, `PRODUCT_TYPE`, `PRODUCT_CATEGORY` | `FISCAL_DATE`, `QUARTER` | product-period | fiscal scope; optional geography/segment filter | `PRODUCT_SUB_GROUP`, `ITEM_TYPE`, `TECHNOLOGY_GROUP` | Treating all product taxonomies as equivalent | Convert dates; review zero-value lines if using quantity | Overlapping product taxonomies can produce conflicting cuts |
| Partner performance | Channel and bill-to view for identifying partner contribution and tier mix. | "Top partners by bookings", "Bookings by partner tier in Q3FY26." | `ACTUAL_BOOKINGS` | `PARTNER_NAME`, `PARTNER_TIER`, `CERTIFICATION_DESCRIPTION`, `BILL_TO_ERP_WIPS_CUSTOMER_NAME` | `FISCAL_DATE`, `QUARTER`, `DATE_NAME` | partner-period | fiscal scope | `PARTNER_SITE_PARTY_KEY`, `ERP_END_CUSTOMER_CUSTOMER_KEY` | Assuming bill-to and partner name are always the same business entity | Convert dates; handle null or placeholder order-line fields with care | Partner hierarchy and bill-to relationships may not be 1:1 |
| Customer hierarchy | End-customer and ultimate-parent view for account concentration and rollups. | "Top end customers", "Bookings by global ultimate." | `ACTUAL_BOOKINGS` | `CUSTOMER_NAME`, `END_CUSTOMER_NAME`, `GLOBAL_ULTIMATE_NAME`, `END_GLOBAL_ULTIMATE_NAME` | `FISCAL_DATE`, `QUARTER` | customer-period or parent-period | fiscal scope | `CUSTOMER_KEY`, `GLOBAL_ULTIMATE_KEY`, `CAV_ACCOUNT_NAME` | Mixing customer and end-customer fields without declaring the rollup rule | Convert dates; validate null keys in selected hierarchy | Multiple customer hierarchy fields can cause double-counting if mixed loosely |
| Geography / segment | Territory, segment, vertical, and country analysis for field performance and mix. | "Bookings by theatre", "Performance by SCMS and country." | `ACTUAL_BOOKINGS` | `LEVEL_1_NAME`-`LEVEL_6_NAME`, `CX_REGION_NAME`, `CX_THEATRE_NAME`, `SCMS_NAME`, `COUNTRY`, `TOP_VERTICAL_MARKET_NAME` | `FISCAL_DATE`, `QUARTER`, `MONTH_NAME` | hierarchy-level-period | fiscal scope and explicit hierarchy level | `SUB_SCMS_NAME`, `DETAIL_VERTICAL_MARKET_NAME`, `SUB_VERTICAL_MARKET_NAME` | Combining multiple geography systems without declaring which one is primary | Convert dates; choose one hierarchy system per output | Sales hierarchy, CX geography, and segment fields are related but not identical |
| Contract term / renewal | Contract-quality view that focuses on term length, start/end dates, and renewal timing. | "What is the term distribution?", "Which contracts renew next quarter?" | `ACTUAL_BOOKINGS`, optionally `QTY_IN_SUBS_MONTHS` | `CONTRACT_DURATION_CLASSIFICATION`, `ENRICHED_CONTRACT_DURATION_IN_FISCAL_MONTHS`, `CONTRACT_NUMBER` | `ENRICHED_SERVICE_CONTRACT_START_DATE`, `ENRICHED_SERVICE_CONTRACT_END_DATE`, `END_OF_SERVICE_CONTRACT_RENEWAL_DATE` | contract or duration bucket | fiscal scope if tying contracts back to booked period | `SERVICE_CONTRACT_START_DATE`, `SERVICE_CONTRACT_END_DATE`, `RENEWAL_TERM_IN_MONTHS` | Raw `SERVICE_CONTRACT_*` as authoritative if enriched fields are present | Convert serial dates; treat negative serial-like dates as null; `CONTRACT_NUMBER = -999.000000` to null | Raw vs enriched contract dates are not yet fully validated |
| Quantity / unit economics | Unit-volume and term-normalized quantity view rather than pure dollar view. | "How many subscription months were sold?", "Compare quantity vs bookings." | `QUANTITY`, `QTY_IN_SUBS_MONTHS`, optionally `LIST_PRICE` and `BASE_PRICE` | `IntersightProduct`, `PARTNER_NAME`, `COUNTRY` | `FISCAL_DATE`, `QUARTER` | product-period or partner-period | fiscal scope | `QuantityAdj`, `PRODUCT_BASE_PRICE_AMOUNT` | `QuantityAdj` as authoritative quantity | Convert dates; inspect negative or zero quantities | `QuantityAdj` semantics are still open; quantity does not directly equal revenue |
| Transaction quality / adjustments | Operational quality view for identifying restatements, adjustment patterns, and attribution logic. | "How many rows are restated?", "What adjustment types affect bookings?" | `ACTUAL_BOOKINGS`, row counts | `TRANSACTION_TYPE`, `ADJUSTMENT_CODE`, `ADJUSTMENT_TYPE`, `ATTRIBUTION_CODE`, `RESTATED_BOOKINGS_PERIOD_YORN` | `FISCAL_DATE`, `BOOKINGS_PROCESS_DATE` | transaction-type-period | fiscal scope; optional non-zero bookings filter | `ADJUSTMENT_DESCRIPTION`, `ORDER_SOURCE` | Assuming `UNKNOWN` means clean or not applicable business logic | Convert dates; keep zero and negative rows visible during QA | Adjustments and restatements can distort topline views if hidden |
| Seller coverage | Rep and coverage analysis using anonymized seller identifiers and hierarchy context. | "Bookings by rep hash", "Coverage mix by sales hierarchy." | `ACTUAL_BOOKINGS` | `SALES_REPRESENTATIVE_NAME`, `EMAIL_ADDRESS`, `LEVEL_1_NAME`-`LEVEL_6_NAME` | `FISCAL_DATE`, `QUARTER` | seller-period | fiscal scope and explicit approval if any rep-level output is sensitive | `SALES_HIERARCHY_KEY`, `CX_OPERATIONS_NAME` | Re-identification or display of raw hashed values in deliverables | Convert dates; treat hashed identifiers as opaque keys only | Seller fields are anonymized; safe use is aggregation only |

## Semantic Routing Rules

Use these as default decision rules when a query is ambiguous. These rules sit
below the field glossary and the intent lookup above. If a user request,
validated finance definition, or control-total reconciliation conflicts with a
rule below, the validated business rule wins.

| Rule Name | Default Rule | Why / Observed Basis | Exception / Override |
|---|---|---|---|
| Default bookings metric | If a request says "bookings" without qualification, default to `ACTUAL_BOOKINGS`. | The workbook carries multiple commercial metrics, and `ACTUAL_BOOKINGS` is the cleanest headline bookings field in the glossary. Sampled workbook rows show positive, zero, and negative values in `ACTUAL_BOOKINGS`, consistent with a primary booked-value measure. | Override only when the request explicitly asks for annualized, multiyear, MRR-style, price, or quantity views. |
| Fiscal date precedence | For QBR trend, period, and rollup reporting, prefer `FISCAL_DATE` and fiscal labels such as `QUARTER`, `MONTH_NAME`, `WEEK_NAME`, and `DATE_NAME`. | The repo contract already prioritizes fiscal fields. In sampled workbook rows, `FISCAL_DATE` is consistently populated and behaves like the reporting calendar anchor. | Use `CISCO_BOOKED_DATE` only when the question is specifically about the booked timestamp rather than fiscal reporting. |
| Booked date vs process date | Treat `BOOKINGS_PROCESS_DATE` as an operational processing timestamp, not the primary QBR period key. | In sampled rows, `BOOKINGS_PROCESS_DATE` tracks the same daily progression as `FISCAL_DATE`, while `CISCO_BOOKED_DATE` can differ materially from `FISCAL_DATE`. | Use `BOOKINGS_PROCESS_DATE` for pipeline QA, latency, or data-processing questions. |
| Official period filter | Do not auto-filter `RESTATED_BOOKINGS_PERIOD_YORN = Y` unless the reporting request says official/restated booked period or a validated control process requires it. | The field clearly exists as a period-logic flag. In the sampled workbook slice, observed non-null values were `Y`, which is not strong enough evidence to make the filter unconditional. | If Finance or the QBR control process confirms this flag is mandatory for official views, elevate it to a hard default. |
| Contract date precedence | Prefer `ENRICHED_SERVICE_CONTRACT_START_DATE` and `ENRICHED_SERVICE_CONTRACT_END_DATE` over raw `SERVICE_CONTRACT_*` in contract and renewal analysis. | The enriched fields are explicitly described as normalized/backfilled in the glossary. Sampled workbook values show raw and enriched contract dates can differ, which supports using the enriched version as the safer default. | Use raw `SERVICE_CONTRACT_*` only for source-system QA or when the user explicitly asks for raw values. |
| Invalid contract-date handling | Treat placeholder-like contract dates and negative serial artifacts as missing. | The glossary already flags negative serial-like values and placeholder patterns. Sampled rows included obviously invalid placeholder-like datetime artifacts in contract date fields. | Only keep such values visible in data-quality diagnostics. |
| Quantity authority | Default to `QUANTITY` as the primary quantity field; use `QuantityAdj` only as a reconciliation or exception field unless business validation says otherwise. | `QUANTITY` is the clearer business-facing field in the glossary. Sampled workbook values showed `QUANTITY` and `QuantityAdj` moving together, but there is not yet enough evidence to promote `QuantityAdj` to default status. | If reconciliation work proves `QuantityAdj` is the official corrected quantity, update this rule. |
| Negative rows handling | Keep negative rows in aggregate bookings and quantity analysis by default, then call out their presence in validation or interpretation. | Sampled workbook rows include negative `ACTUAL_BOOKINGS` and negative `QUANTITY`, indicating reversals, credits, or restatements are part of the line-level fact pattern. | Exclude negative rows only when the user explicitly asks for gross-positive views or a business definition requires it. |
| Geography hierarchy choice | Use one hierarchy family per output: sales hierarchy (`LEVEL_*`), CX geography (`CX_*`), or market/segment (`SCMS_NAME`, vertical fields). Do not blend them casually in the same grouping. | The workbook contains several parallel hierarchy systems. Sampled values show distinct systems like `LEVEL_1_NAME`, `CX_REGION_NAME`, and `SCMS_NAME`, each useful for different reporting contexts. | Blend hierarchies only when the question explicitly calls for a crosswalk or comparison. |
| Customer rollup choice | Declare whether the customer view is `CUSTOMER_NAME`, `END_CUSTOMER_NAME`, or `GLOBAL_ULTIMATE_NAME` before grouping. | The workbook provides multiple customer rollups on the same row. Sampled values show these can differ, so undeclared grouping risks double counting or semantic drift. | If the user names the hierarchy explicitly, follow that request. |
| Seller identity handling | Treat `SALES_REPRESENTATIVE_NAME` and `EMAIL_ADDRESS` as opaque hashed keys for aggregation only. | The glossary marks both as anonymized/hashed, and sampled values are not human-readable identities. | Do not attempt re-identification without a sanctioned mapping table provided by the user. |
| Product taxonomy choice | Choose a primary product lens before grouping: Cisco catalog (`PRODUCT_FAMILY`, `PRODUCT_TYPE`, `PRODUCT_CATEGORY`) or Intersight-specific tags (`IntersightProduct`, `IntersightLicenseTier`, `IntersightConsumption`). | The workbook contains overlapping product taxonomies. The right choice depends on whether the question is general product mix or Intersight-specific motion analysis. | If the ask is ambiguous, prefer Intersight tags for Intersight-specific questions and Cisco catalog fields for broader portfolio views. |

## Open Definition Risks

- Confirm the exact accounting meaning of `ACTUAL_BOOKINGS`, `ANNUALIZED_BOOKINGS`, and `MULTIYEAR_BOOKINGS` before using them interchangeably in QBR slides.
- Validate whether negative rows represent reversals, credits, cancellations, or data restatements. Sample rows show positive and negative quantities for the same order.
- Clarify whether `QuantityAdj` is the authoritative quantity for QBR analysis or only a helper/reconciliation field.
- Confirm the semantic difference between `SERVICE_CONTRACT_*` and `ENRICHED_SERVICE_CONTRACT_*` date columns.
- Confirm whether `RESTATED_BOOKINGS_PERIOD_YORN = Y` should be the filter for official booked-period reporting.

---

## validation_rules

Expected row counts, reconciliation queries, and null-handling rules for Agent 2 (SQL Analyst) validation.

```yaml
expected_row_counts:
  by_geography:
    min: 4
    max: 8
    rationale: "5 LEVEL_1_NAME values (EMEA, Americas, APJ, etc.) + edge cases"
  
  by_segment:
    min: 8
    max: 15
    rationale: "12 SCMS_NAME segments in dataset"
  
  by_geography_segment:
    min: 30
    max: 80
    rationale: "Cross product of 5 geographies x 12 segments, sparse in practice"
  
  by_customer_top_n:
    min: 1
    max: 50
    rationale: "Top N queries should have explicit LIMIT"
  
  by_quarter_single:
    min: 1
    max: 1
    rationale: "Single quarter aggregate should return 1 row"
  
  by_geography_yoy:
    min: 8
    max: 16
    rationale: "5 geographies x 2 quarters (current + prior year)"

reconciliation_queries:
  pApp_total_Q3FY26:
    sql: "SELECT SUM(ACTUAL_BOOKINGS) FROM bookings WHERE \"IntersightConsumption\"='pApp' AND FISCAL_QUARTER_ID=20263"
    expected_range_usd:
      min: 25000000
      max: 35000000
    use_when: "Any pApp Q3 FY26 query for sanity check"
    
  total_row_count:
    sql: "SELECT COUNT(*) FROM bookings"
    expected_value: 455994
    use_when: "Validate cache integrity after DuckDB load"
  
  geography_completeness:
    sql: "SELECT COUNT(DISTINCT \"LEVEL_1_NAME\") FROM bookings WHERE \"LEVEL_1_NAME\" IS NOT NULL"
    expected_range:
      min: 4
      max: 6
    use_when: "Geography dimension queries"

null_handling:
  LEVEL_1_NAME:
    nulls_allowed: false
    action_if_null: "filter out, log count in validation_results"
  
  ACTUAL_BOOKINGS:
    nulls_allowed: false
    sentinel_values: [-999, -1]
    action: "exclude rows with sentinel values, keep genuine negative bookings"
  
  FISCAL_QUARTER_ID:
    nulls_allowed: false
    action_if_null: "exclude row, raise warning if >1% of rows affected"
  
  CUSTOMER_NAME:
    nulls_allowed: true
    action_if_null: "keep row, label as 'Unknown Customer' in output"
  
  IntersightConsumption:
    nulls_allowed: true
    action_if_null: "keep row if query doesn't filter on this dimension"
```

---

## query_templates

Common SQL patterns for Agent 1 (Query Planner) to reference when building queries.

```yaml
trend_with_yoy:
  description: "Metric over current quarter + same quarter last year"
  typical_filters:
    - "IntersightConsumption='pApp'"
  sql_pattern: |
    SELECT 
      {dim} AS dimension,
      FISCAL_QUARTER_ID,
      SHORT_QUARTER_NAME,
      SUM({metric}) AS value
    FROM bookings
    WHERE {filters} AND FISCAL_QUARTER_ID IN ({current_q}, {prior_year_q})
    GROUP BY {dim}, FISCAL_QUARTER_ID, SHORT_QUARTER_NAME
    ORDER BY {dim}, FISCAL_QUARTER_ID
  expected_row_count_hint: "cardinality(dim) * 2"
  example_values:
    current_q: 20263
    prior_year_q: 20253

drill_down:
  description: "Inherit filters from previous query, add filter on parent dim, swap to child dim"
  inherits_from: "previous_query.filters"
  sql_pattern: |
    SELECT 
      {child_dim},
      SUM({metric}) AS value
    FROM bookings
    WHERE {inherited_filters} AND {parent_dim} = '{parent_value}'
    GROUP BY {child_dim}
    ORDER BY value DESC
  example:
    parent_dim: "LEVEL_1_NAME"
    parent_value: "EMEA"
    child_dim: "LEVEL_2_NAME"
  expected_row_count_hint: "5-20 rows for geography drill-down"

customer_movers:
  description: "Top N customers by YoY delta"
  sql_pattern: |
    WITH current AS (
      SELECT CUSTOMER_NAME, SUM({metric}) AS current_value
      FROM bookings
      WHERE FISCAL_QUARTER_ID = {current_q} AND {filters}
      GROUP BY CUSTOMER_NAME
    ),
    prior AS (
      SELECT CUSTOMER_NAME, SUM({metric}) AS prior_value
      FROM bookings
      WHERE FISCAL_QUARTER_ID = {prior_year_q} AND {filters}
      GROUP BY CUSTOMER_NAME
    )
    SELECT 
      COALESCE(c.CUSTOMER_NAME, p.CUSTOMER_NAME) AS customer,
      c.current_value,
      p.prior_value,
      (c.current_value - p.prior_value) AS yoy_delta
    FROM current c
    FULL OUTER JOIN prior p ON c.CUSTOMER_NAME = p.CUSTOMER_NAME
    ORDER BY ABS(c.current_value - p.prior_value) DESC
    LIMIT {limit}
  default_limit: 20
  expected_row_count: "exactly {limit} rows"

simple_aggregate:
  description: "Single metric, single time period, one or more dimensions"
  sql_pattern: |
    SELECT 
      {dim_list},
      SUM({metric}) AS value
    FROM bookings
    WHERE {filters}
    GROUP BY {dim_list}
    ORDER BY value DESC
  expected_row_count_hint: "product of dimension cardinalities"
```

---

## insight_templates

Formatted insight string patterns for Agent 2 (SQL Analyst) to use when generating insights.

```yaml
emoji_map:
  geo: "🌍"
  up: "📈"
  down: "📉"
  warn: "⚠️"
  star: "⭐"
  fire: "🔥"

top_performer:
  template: "{emoji_geo} {dim_value} leads with ${value:,.1f}M in {fiscal_period} ({pct:.0f}% of total)"
  required_citations: ["value", "total", "fiscal_period", "dim_value"]
  example: "🌍 EMEA leads with $12.4M in Q3 FY26 (43% of total)"

growth_leader:
  template: "{emoji_up} {dim_value} grew +{pct:.1f}% YoY (${delta:,.1f}M increase)"
  required_citations: ["dim_value", "pct", "delta", "current_value", "prior_value"]
  example: "📈 APJ grew +35.2% YoY ($2.1M increase)"

decline_alert:
  template: "{emoji_down} {dim_value} declined {pct:.1f}% YoY (${delta:,.1f}M decrease)"
  required_citations: ["dim_value", "pct", "delta", "current_value", "prior_value"]
  example: "📉 Americas declined -12.3% YoY ($1.5M decrease)"

significant_changes:
  template: "{emoji_warn} {n} of {total} {dim_type} show significant change (>±{threshold}%)"
  required_citations: ["n", "total", "threshold"]
  example: "⚠️ 3 of 5 geographies show significant change (>±20%)"

concentration_insight:
  template: "{emoji_star} Top {n} {dim_type} account for {pct:.0f}% of {fiscal_period} {metric_name}"
  required_citations: ["n", "pct", "fiscal_period", "metric_name"]
  example: "⭐ Top 3 geographies account for 78% of Q3 FY26 bookings"

outlier_alert:
  template: "{emoji_fire} {dim_value} is an outlier with {value_description} ({comparison})"
  required_citations: ["dim_value", "value", "comparison_metric"]
  example: "🔥 Enterprise segment is an outlier with $18.2M (2.3x median segment)"

citation_contract:
  description: "Every insight MUST include a citations object"
  required_fields:
    - primary_value: "The main numeric value mentioned in the insight"
    - metric: "Column name for the metric (e.g., ACTUAL_BOOKINGS)"
    - filter_to_reproduce: "SQL WHERE clause fragment that isolates this specific data point"
    - comparison_value: "If comparing, the denominator or baseline value"
    - comparison_meaning: "Human explanation of what comparison_value represents"
  example:
    text: "🌍 EMEA leads with $12.4M in Q3 FY26 (43% of total)"
    citations:
      primary_value: 12400000
      metric: "ACTUAL_BOOKINGS"
      filter_to_reproduce: "LEVEL_1_NAME='EMEA' AND FISCAL_QUARTER_ID=20263"
      comparison_value: 28800000
      comparison_meaning: "total of all geographies in Q3 FY26"
```
