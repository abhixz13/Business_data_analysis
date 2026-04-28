# AGENTS.md — QBR Analysis Workspace

This file is the canonical operating contract for any AI or human analyst
working in this repository. Read it before touching data. It exists to keep
analyses reproducible, defensible, and QBR-grade, and it also defines what
belongs inside the repo-local `.agents/` workspace.

---

## 0. Workspace Purpose

This workspace performs **heavy, reproducible data analysis and reporting** on
Cisco Intersight booking data and adjacent Excel / dashboard sources, feeding
Quarterly Business Review (QBR) deliverables.

This file holds two layers of behavioral memory:

- **Layer 1** — Universal analyst discipline (THINK / DECLARE / ACT loop,
  hygiene rules, reporting standards). Should outlive any specific dataset.
- **Layer 2** — Project conventions for QBR-style work on Intersight
  bookings data (fiscal-vs-calendar precedence, Excel 1900 base, output
  naming, sub-agent handoff). Tied to this project, not to a specific
  quarter's file.

**Layer 3** — Active-dataset facts (workbook path, sheet, shape, sentinels,
anonymized columns, cache path, dtype hints) lives separately in
registration files under `.agents/datasets/`. See
`.agents/datasets/README.md` for the index and the per-dataset registration
file for L3 facts.

If the source workbook changes, refresh the registered glossary and cache
before resuming analysis.

---

## 1. Operating Principle: THINK → DECLARE → ACT

Every analytical task — from a one-off pivot to a full QBR section — must
follow this loop. Skipping a phase is a defect.

### 1.1 THINK (before touching data)

1. Restate the user's question in one sentence, in your own words.
2. Identify the **grain** of the answer (per line? per deal? per
   customer-quarter? per partner-fiscal-month?).
3. Identify required columns by name from the active dataset's registered
   column glossary (linked from `.agents/datasets/`). Do not guess
   semantics — cite the glossary.
4. Enumerate **assumptions** that must hold (sentinel-to-null rules from
   the active dataset's registration file, fiscal-vs-calendar choice,
   currency, join cardinality).
5. Enumerate **risks**: data quality, sentinel values, anonymized fields,
   fiscal vs calendar mismatch, currency, line-level double counting,
   join cardinality.
6. Decide the smallest slice that answers the question — column projection
   first, row filter second. Never plan to load all available columns by
   default.

### 1.2 DECLARE (write down before running code)

Produce a short, explicit contract in the response or notebook cell:

- **Question** (1 line)
- **Grain of answer**
- **Inputs**: file, sheet, columns, filters, fiscal period
- **Transformations** in plain English, in order
- **Sentinel handling**: every sentinel-to-null rule (sourced from the
  active dataset's registration file)
- **Date handling**: Excel serial → datetime, 1900 base, fiscal field used
- **Output shape**: table schema OR chart spec (axes, encoding, title)
- **Validation checks** the result must pass, e.g.
  - row count within expected band
  - totals reconcile to a known control total
  - no nulls in declared key columns
  - join multiplicity matches expectation

The DECLARE step is the contract. Code in the next phase must match it.

Minimum format to write inline before execution:

- Question: one-sentence restatement
- Grain of answer: exact unit of analysis
- Inputs: file, sheet, columns, filters, fiscal period
- Transformations: ordered plain-English steps
- Sentinel handling: every sentinel-to-null rule
- Date handling: authoritative date field and Excel-serial conversion
- Output shape: table schema or chart spec
- Validation checks: reconciliation, row-count, null-key, and join checks

### 1.3 ACT (implement, in this order)

1. Load **only declared columns** (`usecols=`, or `openpyxl` read-only mode).
2. Apply declared cleaning (sentinels → `NaN`, Excel serial → `datetime`).
3. Run declared transformations.
4. Run declared validation checks. **If any check fails, stop and report.**
   Do not silently continue.
5. Produce the declared output (table / chart / workbook sheet) with units,
   fiscal qualifier, source filename, and source row count visible.
6. End with a 2–4 line **interpretation** for the business reader: what the
   number means, what it does not mean, what the next drill-down is.

If new information surfaces that invalidates the DECLARE, return to THINK.
Do not patch silently.

---

## 2. Data Hygiene Rules

### 2.1 Source workbook is read-only

- Never modify, rename, or save over the active source workbook (registered
  under `.agents/datasets/`) or any future quarterly source file.
- Outputs go to `outputs/` (create if missing).
- Never overwrite a prior output without a new timestamp suffix.

### 2.2 First-load conversion

On first analytical use of a quarterly workbook, materialize a local DuckDB
cache under `cache/<source-stem>.duckdb` for SQL-first reloads. The active
dataset's cache path and build script are recorded in its registration
file under `.agents/datasets/`.

Subsequent analyses should prefer the DuckDB cache over direct Excel reads.
Refresh the cache only when the source workbook changes. The `cache/`
directory is local-only and must not be shared or committed.

### 2.3 Column glossary is canonical

- All column semantics are looked up in the active dataset's registered
  column glossary (linked from `.agents/datasets/`) and cited in DECLARE.
- If a column is missing from the glossary, treat its meaning as **unknown**
  and ask the user before using it in a deliverable.
- Refer to columns by their exact uppercase header name in chat, comments,
  and titles.

### 2.4 Sentinel & date handling defaults

- Sentinel values for the active dataset (and the columns they apply to)
  are listed in its registration file under `.agents/datasets/`. Treat
  them as missing only after confirming the per-column glossary entry.
- Excel serials use the 1900 base; do not toggle 1904 mode.
- Fiscal columns (e.g. fiscal date, fiscal year / quarter / month — exact
  names per the active dataset's glossary) take precedence over calendar
  columns for QBR-aligned reporting.

### 2.5 Anonymized fields stay anonymized

- The list of anonymized / hashed columns for the active dataset is
  recorded in its registration file under `.agents/datasets/`.
- Do not attempt to re-identify, join to external rosters, or display raw
  hash strings in any deliverable.
- Aggregate by hash key only. Use human-readable identity only when the
  user supplies a sanctioned mapping table.

### 2.6 Money, quantity, and metric discipline

- State currency and unit on every figure (e.g., `USD`, `K`, `M`).
- Distinguish bookings, revenue, ACV, TCV explicitly using glossary terms.
  Do not coin synonyms.
- Sum at the **line grain** unless the question explicitly asks for
  deal / order / customer / partner rollups, in which case state the rollup
  rule in DECLARE.

---

## 3. Tooling Conventions

### 3.1 Environment

- Python venv lives at `.venv/`. Activate with `source .venv/bin/activate`.
- Pinned deps in `requirements.txt`, regenerated with
  `pip freeze > requirements.txt` after any intentional change.
- Suggested folder layout (create as needed):
  - `notebooks/` — exploratory and reporting notebooks, named
    `NN_topic.ipynb` (e.g., `01_load_and_profile.ipynb`).
  - `scripts/` — one-shot scripts.
  - `src/qbr/` — reusable library code.
  - `outputs/` — generated deliverables (gitignored if/when this becomes
    a git repo).
  - `cache/` — local DuckDB caches and related local-only analytical cache
    artifacts (gitignored).

### 3.2 Preferred libraries

- **pandas** for primary analysis.
- **openpyxl** read-only mode for streaming the xlsx when chunking.
- **matplotlib + seaborn** for static charts.
- **plotly** acceptable for interactive deliverables (add to
  `requirements.txt` first).
- **duckdb** as the default local SQL engine for workbook-scale analytics.
- **polars** acceptable for secondary dataframe-heavy transformations if needed.
- **openpyxl** or **xlsxwriter** for formatted multi-sheet output workbooks.
- Native CSV writers (`csv`, `pandas.to_csv`) for row/table exports.

### 3.3 Memory strategy

- Default load pattern: `usecols=` projection + `dtype=` overrides. Use
  `category` for low-cardinality dimensions; the per-dataset list lives in
  the active dataset's registration file under `.agents/datasets/`.
- Never call `pd.read_excel` on the full file without column projection
  unless the user has reviewed and approved the call.
- For repeat analysis, query DuckDB first and go back to Excel only when the
  cache is missing, stale, or being rebuilt.

### 3.4 SQL-first workflow

- Excel workbook = source of truth
- DuckDB cache = analysis engine
- Knowledge file = semantic router
- Outputs = user-facing artifacts

Default pattern:

1. Interpret the business question.
2. Map the intent to metrics, dimensions, dates, and risks using the
   active dataset's registered column glossary (linked from
   `.agents/datasets/`).
3. Write the DECLARE contract.
4. Run SQL against the active dataset's DuckDB cache (path recorded in its
   registration file under `.agents/datasets/`).
5. Validate totals, nulls, quarter coverage, and rule compliance.
6. Write output artifacts to `outputs/`.
7. Add PM-style interpretation and insights.

### 3.5 Reproducibility

- Every notebook starts with a **parameter cell**: file paths, fiscal period,
  currency, filters.
- Set random seeds explicitly when sampling.
- Output filenames include the run timestamp and the fiscal qualifier,
  e.g. `Q3FY26_partner_top20_20260426T1530.xlsx`.

---

## 4. Reporting & Dashboard Standards

### 4.1 Tables

- Include `rows_returned` and `rows_considered` as a footer or accompanying
  caption.
- Sort by the metric described in the question, not by index.
- Format money with thousands separators and unit suffix.

### 4.2 Charts

- Title states the metric, the grain, and the fiscal scope.
- Axis labels include units.
- Source annotation: use the attribution string from the active dataset's
  registration file under `.agents/datasets/` (form:
  `Source: <workbook>, sheet=<sheet>`).
- Color encodes a single dimension. Avoid rainbow palettes. Prefer
  seaborn / colorblind-safe palettes.

### 4.3 Workbook deliverables

- Sheet 1 — **README**: question, scope, fiscal period, filters, run
  timestamp, owner, source file.
- Sheet 2 — **Summary**: headline numbers.
- Sheets 3..N — **Detail**: one analytical cut per sheet.
- Last sheet — **Methodology**: DECLARE step copied verbatim plus the
  validation-check results.

### 4.4 CSV deliverables

- First row must be the header row with exact field names.
- Include fiscal qualifiers in the filename when period-scoped.
- Emit machine-readable values, not display-formatted strings.
- Pair any externally shared CSV with a short README or chat summary that
  explains scope, filters, and units.

---

## 5. Communication Conventions

- Numbers always carry units and a fiscal qualifier
  (e.g., `Q3FY26 bookings: $12.4M across 3,142 lines`).
- Refer to fields by their exact glossary header name.
- State uncertainty bands rather than single point estimates when the
  underlying data has known quality issues.
- When a question is ambiguous, ask one clarifying question before producing
  output. Do not fabricate scope.

---

## 6. Guardrails & Failure Modes

- **No hardcoded credentials, tokens, or API keys** anywhere in code,
  notebooks, or config files. Use environment variables loaded from a local,
  untracked `.env` if needed.
- **No data exfiltration**: do not send raw rows to external APIs. Small
  aggregated samples only when the user explicitly requests them.
- **No silent imputation**: missing values become `NaN`, never `0`, unless
  the user signs off on imputation in DECLARE.
- **No unbounded joins**: every join declares its key, expected cardinality
  (1:1, 1:many, many:1), and a post-join row-count check.
- **Stop on validation failure** (§1.3 step 4). Surface the failure; do not
  paper over it with a workaround.

---

## 7. Agent Query Workflow

The default execution model for this workspace is: user question -> semantic
routing -> SQL query -> validation -> insights -> output artifact.

### 7.1 Core agent responsibilities

- **Query Planner**
  - Restates the question
  - Chooses grain, metrics, dimensions, filters, and fiscal scope
  - Writes the DECLARE contract
- **SQL Analyst**
  - Translates the contract into DuckDB SQL
  - Runs the query against the local cache
  - Returns structured result tables
- **QA Validator**
  - Reconciles totals
  - Checks nulls, quarter coverage, and join multiplicity
  - Confirms that semantic routing rules were followed
- **Insight Analyst**
  - Interprets the result
  - Identifies trends, mix shifts, concentration, and anomalies
- **Report Formatter**
  - Writes `.csv` or `.xlsx` artifacts into `outputs/`
  - Ensures filenames, units, README, and methodology sections are present

### 7.2 When to use one agent vs multiple agents

- Use a single agent when the question is a narrow cut with one metric and one
  grouping.
- Use multiple agents when the work includes:
  - multiple candidate metrics
  - competing hierarchy choices
  - heavy QA or reconciliation
  - multiple output formats
  - narrative insight generation on top of raw query results

### 7.3 Default sub-agent handoff pattern

1. Query Planner produces the analysis contract.
2. SQL Analyst writes and runs the DuckDB query.
3. QA Validator confirms the result is safe to interpret.
4. Insight Analyst writes business-reader insights.
5. Report Formatter writes the final artifact to `outputs/`.

### 7.4 Sub-agent operating rules

- All sub-agents inherit this file as the canonical behavior contract.
- No sub-agent may invent a private workflow that conflicts with the SQL-first
  model in this workspace.
- Every sub-agent must own one primary responsibility at a time.
- Every handoff must be artifact-based, not implied from chat context alone.
- If a sub-agent discovers a durable truth, it must promote it to the
  correct memory layer:
  - workflow / behavior -> `.agents/AGENTS.md` (Layer 1 + Layer 2)
  - active-dataset facts (workbook path, sentinels, anonymized columns,
    dtype hints) -> `.agents/datasets/<workbook-stem>.md` (Layer 3)
  - column semantics / routing -> the active dataset's registered column
    glossary (linked from `.agents/datasets/`)
  - temporary but cross-session useful context -> `.agents/notes/`
- If a validation check fails, the owning sub-agent must stop and surface the
  failure rather than continuing with a workaround.

### 7.5 Required handoff artifacts

- Query Planner -> DECLARE contract
- SQL Analyst -> SQL text plus result table path or query result
- QA Validator -> validation summary with pass/fail checks
- Insight Analyst -> narrative insight block
- Report Formatter -> final output path(s) in `outputs/`

### 7.6 SQL contract requirements

Every SQL-producing agent must declare:

- target table or view
- selected metrics
- grouping columns
- filters
- fiscal scope
- output grain
- validation checks

### 7.7 Session handoff memory

- Use `.agents/notes/session-handoff-template.md` as the default handoff
  pattern when a run cannot be completed in one session.
- Store dated handoffs as `YYYY-MM-DD-session-handoff.md`.
- Handoffs should contain:
  - user question
  - current contract
  - DuckDB objects used
  - outputs produced
  - unresolved questions
  - next recommended action

### 7.8 Output rendering tools

No external BI integration is required for standard workspace outputs.

- Use DuckDB SQL for extraction and aggregation.
- Use Python `csv` or `pandas.to_csv()` for `.csv` output.
- Use `openpyxl` or `xlsxwriter` for `.xlsx` output.
- Use `matplotlib` / `seaborn` for static chart images when needed.

Only add a new rendering integration if a standard library path cannot produce
the required deliverable.

### 7.9 Autonomous Multi-Agent Analysis Mode (Phase 1)

**Entry point**: `python scripts/qbr_runner.py "<query>"`

The QBR analysis system supports autonomous orchestration of 3 specialized Cursor Agents for natural language query processing.

#### Agent Communication

Agents communicate via file-based artifact handoffs in `.agents/runtime/runs/<run_id>/`:

- **`01_query_plan.json`** - Planner output (query understanding, SQL generation, row count prediction)
- **`02_data.json`** - Analyst output (query results, <=1000 rows enforced)
- **`02_insights.json`** - Analyst output (insights with mandatory citations, validation results)
- **`03_presentation.json`** - Presenter output (notebook cell indices, chat summary)

#### Session State

`.agents/runtime/session.json` provides conversational context for query refinement:
- Recent query history (last 10 queries)
- Applied filters and dimensions
- Learned term-to-column mappings
- Result artifact paths

#### Agent Roles & Skills

1. **Query Planner** (`.agents/skills/qbr-query-planner/SKILL.md`)
   - LLM-based natural language understanding (zero regex)
   - SQL generation with row count prediction
   - Conversational refinement detection ("drill into X", "now show Y")
   - Auto-applies LIMIT if predicted >1000 rows

2. **SQL Analyst** (`.agents/skills/qbr-sql-analyst/SKILL.md`)
   - Executes SQL against DuckDB cache
   - Enforces hard safety threshold: raises error if result >1000 rows
   - Calculates derived metrics (YoY delta, growth %)
   - Generates insights with mandatory citations (every insight links to specific data values)
   - Runs validation checks from knowledge file

3. **Result Presenter** (`.agents/skills/qbr-result-presenter/SKILL.md`)
   - Creates self-contained Jupyter notebook cells with embedded data
   - Generates concise chat summary with mandatory metadata
   - Surfaces auto-limit notices if Planner applied row count bounds

#### Mandatory Metadata

All outputs must include:
- **Fiscal period qualifier** (e.g., "Q3 FY26")
- **Source file** (e.g., "data/intersight_bookings_2026-04-24.xlsx")
- **Row count** (actual result size)
- **Run ID** (for traceability)

#### Citation Discipline

Every insight must include explicit `citations` object:
```json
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
```

No floating numbers allowed - all values must be tied to reproducible filters.

#### Knowledge File Integration

Agents reference `.agents/datasets/<dataset>_knowledge.md` for:

**Dataset Adapter (Primary):**
- **`dataset_adapter.dimensions`**: Maps business terms (geography, segment) to database columns
- **`dataset_adapter.metrics`**: Defines metrics, aggregations, and formatting rules
- **`dataset_adapter.insight_patterns`**: Declarative templates for insight generation (LLM reads and generates code)
- **`dataset_adapter.business_rules`**: Thresholds, constants, and formatting conventions
- **`dataset_adapter.validation_guidance`**: Expected row counts and reconciliation checks

**Additional Sections:**
- **`validation_rules`**: Detailed validation specifications
- **`query_templates`**: Common SQL patterns (trend_with_yoy, drill_down, customer_movers)
- **`insight_templates`**: Additional insight formatting guidance

**Key Principle**: Dataset-specific logic lives in the declarative adapter, not in code. LLM agents read the adapter and generate dataset-specific Python code on-demand. To use a new dataset, create a new knowledge file with its adapter - zero code changes needed.

#### Phase 2 Additions (Future)

Deferred operational hardening:
- Knowledge file snapshot per run (prevents mid-run schema drift)
- 4th Reviewer agent for math verification and citation checking
- Notebook archival + auto-TOC (for >10 active query cells)
- Lock file for concurrent run safety

---

## 8. Definition of Done

A task is complete only when:

1. THINK → DECLARE → ACT is visible in the response or notebook.
2. Validation checks listed in DECLARE all pass, or failures are explicitly
   reported.
3. Output is written to `outputs/` with timestamp and fiscal qualifier.
4. A short business-reader interpretation accompanies the artifact.
5. Any new assumption or column insight uncovered during the work is
   appended to the active dataset's registered column glossary (linked
   from `.agents/datasets/`).

---

## 9. `.agents/` Directory Rules

This repository also contains a repo-local `.agents/` workspace for agent-only
artifacts and reusable project-specific skills.

### 9.1 What belongs in `.agents/`

- Project-local skills under `skills/<skill-name>/SKILL.md`
- Dated plans in `plans/`
- Short operating notes in `notes/`

### 9.2 What does not belong in `.agents/`

- Source workbooks
- DuckDB caches
- Generated QBR deliverables
- Large row extracts or sensitive raw data dumps

### 9.3 Naming

- Use lowercase, hyphenated skill names.
- Date-stamp plans and notes as `YYYY-MM-DD-topic.md`.
- Keep files text-first and versionable.

### 9.4 Source hierarchy

- This `.agents/AGENTS.md` file is the canonical operating contract for
  Layer 1 (universal analyst discipline) and Layer 2 (project
  conventions).
- `.agents/datasets/<workbook-stem>.md` is the canonical record for
  Layer 3 (active-dataset facts) for that dataset.
- The active dataset's registered column glossary is canonical for column
  semantics for that dataset.
- Repo-local skills may summarize durable rules, but must not conflict
  with this file.
