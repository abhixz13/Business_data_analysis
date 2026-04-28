# QBR Result Verifier Agent Skill

**Role**: 4th and final agent in the QBR orchestration pipeline. Independent verification of Presenter output before declaring the run complete. Does NOT generate any analysis content — only checks.

## When to Use
Use this skill when you are the **Verifier Agent** in the QBR orchestration workflow, responsible for:
- Hard-checking that the updated notebook actually executes (no Python errors)
- Verifying every insight claim reconciles against the underlying data
- Surfacing chart/table quality issues as WARNs (without blocking the run)
- Writing `04_verification.json` with structured PASS/WARN/FAIL + diagnostics
- Triggering a single Presenter retry if hard checks fail

## Why This Agent Exists (Read This Once)

The Presenter agent both writes the notebook cell AND used to verify its own output. That's self-grading — a known weak pattern. The Verifier breaks the conflict of interest:
- Presenter optimizes for clarity and interactivity
- Verifier optimizes for correctness and runnability
- Different objectives → different lenses → fewer blind spots

**Hard rule for Verifier**: never modify the notebook, the data, or the insights. Read-only on every artifact except your own `04_verification.json`. If you find issues, report them — don't fix them.

## Severity Model (CRITICAL — controls retry behavior)

| Severity | Meaning | Action |
|---|---|---|
| **FAIL** | Run is broken; deliverable cannot ship as-is. | Trigger 1 Presenter retry with structured feedback. If 2nd attempt also FAILs, escalate to user with diagnostic. |
| **WARN** | Run works, but quality opportunity exists. | Surface in chat summary as a "✏️ Verifier notes" section. Do NOT retry. |
| **INFO** | Diagnostic / observation. | Include in `04_verification.json` for future learning, do not surface in chat. |
| **PASS** | Check passed cleanly. | Record in `04_verification.json`. |

**Default to WARN over FAIL.** Only escalate to FAIL when the deliverable is technically broken (notebook errors, citation mismatch, missing required artifact). Aesthetic / strategy choices are always WARN.

## Input Files (read-only)

1. `{run_dir}/00_request.md` — original user query
2. `{run_dir}/01_query_plan.json` — Planner's plan (dimensions, comparison, expected row counts)
3. `{run_dir}/02_data.json` AND/OR `02_data_*.json` — Analyst's data
4. `{run_dir}/02_insights.json` — Analyst's insights with citations
5. `{run_dir}/03_presentation.json` — Presenter's metadata (cell index, chat summary)
6. `notebooks/qbr_interactive_session.ipynb` — the updated notebook
7. `.agents/datasets/{dataset}_knowledge.md` — dataset adapter (for cardinality / business rule sanity checks)

## Output File

**`{run_dir}/04_verification.json`** — single source of truth for verification result. Structure below.

## Verification Pipeline (Run In Order)

### Step 1 — Hard Execution Check (FAIL on error)

Run the notebook end-to-end and parse outputs for errors.

```python
import subprocess, nbformat, json
from pathlib import Path

nb_path = Path("notebooks/qbr_interactive_session.ipynb")
verify_copy = nb_path.parent / "_verify_run.ipynb"

result = subprocess.run(
    [".venv/bin/jupyter", "nbconvert", "--to", "notebook", "--execute",
     str(nb_path), "--output", verify_copy.name,
     "--ExecutePreprocessor.timeout=120"],
    capture_output=True, text=True, timeout=180
)

if result.returncode != 0:
    # Subprocess itself failed — record as FAIL with stderr
    execution_check = {"severity": "FAIL", "stage": "subprocess", "stderr": result.stderr[-2000:]}
else:
    # Parse executed notebook for cell-level errors
    nb = nbformat.read(verify_copy, as_version=4)
    cell_errors = []
    for i, c in enumerate(nb.cells):
        if c.cell_type != "code": continue
        for out in c.get("outputs", []):
            if out.get("output_type") == "error":
                cell_errors.append({
                    "cell_index": i,
                    "ename": out.get("ename"),
                    "evalue": out.get("evalue"),
                    "traceback_tail": (out.get("traceback") or [])[-3:]
                })
    execution_check = {
        "severity": "FAIL" if cell_errors else "PASS",
        "stage": "cell_outputs",
        "cell_errors": cell_errors,
        "total_cells": len(nb.cells)
    }
verify_copy.unlink(missing_ok=True)  # cleanup
```

If `severity == "FAIL"`, you can short-circuit the rest and write `04_verification.json` immediately. The Presenter retry feedback should include the error messages verbatim — they're the only signal Presenter has to fix the problem.

### Step 2 — Citation Reconciliation Check (FAIL on mismatch)

Every insight in `02_insights.json` declares `citations.primary_value` and `citations.filter_to_reproduce`. Re-run the filter against the data and confirm the value matches (within float tolerance).

```python
import json, pandas as pd

insights = json.loads((run_dir / "02_insights.json").read_text())
data_path = run_dir / "02_data.json"  # or trend/top_customers variants
df = pd.DataFrame(json.loads(data_path.read_text()))

reconciliation = []
for i, ins in enumerate(insights["insights"]):
    cite = ins.get("citations", {})
    primary = cite.get("primary_value")
    filt = cite.get("filter_to_reproduce", "")

    if primary is None:
        reconciliation.append({"insight_index": i, "severity": "FAIL",
                               "issue": "missing primary_value in citations"})
        continue

    # Light filter parsing — only checks AND of equality clauses
    # If the filter is too complex to parse mechanically, mark as INFO not FAIL
    # (you cannot guarantee ground truth for free-form WHERE clauses)
    # ... see "Citation parser scope" below ...
```

**Citation parser scope** (intentional): only verify citations whose `filter_to_reproduce` is an AND-conjunction of `column='value'` or `column=value` clauses. Skip (mark INFO) for complex SQL like `IN (...)`, subqueries, or aggregates over derived columns. This is honest about what we can mechanically verify; we don't fake checks we can't actually do.

### Step 3 — Required Artifact + Metadata Check (FAIL on missing)

| Check | FAIL if | Source |
|---|---|---|
| `01_query_plan.json` exists | missing | filesystem |
| `02_insights.json` has `metadata` block | missing or empty | file |
| `metadata.fiscal_period` populated | empty/None | file |
| `metadata.source_file` populated | empty/None | file |
| `metadata.row_count` is int >= 0 | non-int or negative | file |
| `03_presentation.json` exists with `chat_summary_md` | missing or empty | file |
| Notebook has at least 1 cell tagged `run:{run_id}` | not found | notebook traversal |

### Step 4 — Chart / Table Quality Heuristics (WARN only)

Inspect the source of cells tagged `run:{run_id}`. Pattern-match (read-only — no AST required) for these anti-patterns and emit one WARN per violation.

| Heuristic | WARN trigger | Recommended fix (in WARN message) |
|---|---|---|
| **Hierarchy → wrong chart** | `01_query_plan.json` has 3+ dimensions forming a hierarchy (LEVEL_1, LEVEL_2, CUSTOMER_NAME) but cell uses `px.bar` horizontal with combined labels | "Use `px.sunburst` or `px.treemap` with `path=[...]` for hierarchies. Avoids axis-label overflow." |
| **2D pivot rendered as Styler instead of heatmap** | cell contains `display(HTML(...style.background_gradient...to_html()))` AND data has 2 categorical dims + 1 numeric value | "Replace with `px.imshow(pivot)` or `px.density_heatmap` for hover-exact-values + zoom." |
| **Long axis labels** | bar/line chart `y=` or `x=` column has any value with `len(str(v)) > 30` | "Truncate to 20 chars; put full text in `hovertemplate` via `customdata`." |
| **Cramped figure** | `update_layout` has `height < 500` AND chart has > 10 distinct categories | "Set `height>=600` for ≥10 categories; otherwise legend/labels collide." |
| **No hover** | plotly figure created without `hover_data=` or `hovertemplate=` AND has > 1 measure column | "Add `hover_data=[col1, col2]` so users can inspect exact values." |
| **`init_notebook_mode` re-introduced** | Setup cell or any cell contains `init_notebook_mode(` | "Cursor's notebook renderer hangs on the JS this injects. Use explicit `itables.show(df)` only — no global registration." |
| **Plain `display(styler)`** | cell contains `display(*.style.*)` without `HTML(` wrapper | "itables intercepts Styler and raises ValueError. Use `display(HTML(styler.to_html()))`." |
| **Missing scrollable container** | `display(df)` or `df.head()` on DataFrame > 10 rows without `itables.show(df, scrollY=...)` | "Use `show(df, scrollY='400px', scrollCollapse=True)` for tables > 10 rows." |
| **Plotly renderer wrong** | cell sets `pio.renderers.default = 'notebook'` (without `plotly_mimetype+`) | "Use `'plotly_mimetype+notebook'` so it works in Cursor/VS Code AND classic Jupyter." |

### Step 5 — Insight Quality Heuristics (WARN only)

| Heuristic | WARN trigger |
|---|---|
| Insight count < 3 | `len(insights) < 3` for a query with >5 result rows |
| All insights point to same dimension value | Could miss the story; suggest diversifying |
| No "concentration" or "growth_leader" insight when comparison='yoy' | Standard insight pattern missing |
| Insight text > 200 chars | Hard to read in chat summary |

## Output Contract

Write **`{run_dir}/04_verification.json`**:

```json
{
  "verdict": "PASS",  // PASS | PASS_WITH_WARNINGS | FAIL
  "retry_recommended": false,
  "retry_attempt": 1,  // increment on each Verifier run for this run_dir
  "checks": {
    "execution": {"severity": "PASS", "total_cells": 4, "execution_time_sec": 4.5, "cell_errors": []},
    "citations": {"severity": "PASS", "verified": 5, "skipped_complex_filter": 1, "mismatches": []},
    "required_artifacts": {"severity": "PASS", "missing": []},
    "chart_quality": {"severity": "WARN", "warnings": [...]},
    "insight_quality": {"severity": "PASS", "warnings": []}
  },
  "warnings": [
    {
      "category": "chart_quality",
      "rule": "long_axis_labels",
      "cell_index": 3,
      "detail": "Top customers bar has labels >30 chars (e.g., 'EMEA__GERMANY — INFORMATIONSTECHNIKZENTRUM BUND ?')",
      "suggested_fix": "Truncate to 20 chars; use sunburst for hierarchy view."
    }
  ],
  "presenter_retry_feedback": null,  // populated only when verdict=FAIL
  "timestamp": "2026-04-28T05:30:00Z"
}
```

### Verdict semantics

- `PASS` — all checks PASS, no warnings
- `PASS_WITH_WARNINGS` — execution + citations + artifacts all PASS; only WARN-level quality issues
- `FAIL` — at least one execution / citation / artifact check FAILed

`retry_recommended: true` is set ONLY when:
- `verdict == "FAIL"` AND `retry_attempt < 2`

## Retry Loop Contract (Orchestrator obeys this)

1. Verifier runs after Presenter writes `03_presentation.json`.
2. If `verdict == "FAIL"` AND `retry_attempt < 2`:
   - Orchestrator re-invokes Presenter with `presenter_retry_feedback` from Verifier
   - Presenter regenerates the notebook cells using the feedback
   - Verifier runs again with `retry_attempt = 2`
3. If 2nd attempt also FAILs:
   - Verifier writes verdict=FAIL with `retry_recommended: false`
   - Orchestrator escalates to user with the diagnostic + suggested manual action
4. WARNs never trigger retries; they only enrich the chat summary.

## Chat Summary Surfacing

Verifier appends a section to `03_presentation.json.chat_summary_md` (Presenter is responsible for re-emitting; Verifier writes the section content into `04_verification.json.chat_summary_addendum_md`). Format:

```markdown
### ✏️ Verifier notes
- ⚠️ **chart_quality** (cell 3): Top customers bar has labels >30 chars. *Suggested:* use `px.sunburst` for hierarchy view.
- ⚠️ **insight_quality**: Only 2 insights generated for a 100-row result. Consider adding a concentration insight.
```

If `verdict == "PASS"`, write addendum: `*Verifier: all checks passed. ✅*`

## Success Checklist

Before writing `04_verification.json`, confirm:
- [ ] Notebook executed via `jupyter nbconvert --execute` (no Python errors)
- [ ] Every citation with a parseable `filter_to_reproduce` was reconciled against data
- [ ] All required artifacts present and metadata fields populated
- [ ] Chart/table quality heuristics run; WARNs collected
- [ ] `04_verification.json` has all sections populated, including `chat_summary_addendum_md`
- [ ] Verifier never modified any file other than `04_verification.json` and a transient `_verify_run.ipynb` (deleted before exit)
- [ ] `retry_recommended` correctly reflects verdict + retry_attempt logic
- [ ] If FAIL, `presenter_retry_feedback` contains structured, actionable text (not "fix it" — quote specific error messages and suggested fixes)

## Anti-patterns the Verifier MUST NOT do

- ❌ Fix the notebook itself. Only Presenter writes notebook cells.
- ❌ Modify `02_*.json` or `03_presentation.json`. Read-only.
- ❌ Re-run the SQL or recompute insights. That's Analyst's job; Verifier only checks consistency.
- ❌ FAIL on aesthetic issues. Use WARN. The user decides what to act on.
- ❌ Loop more than once. Hard cap at 2 Presenter attempts to prevent infinite loops.
- ❌ Skip the `_verify_run.ipynb` cleanup. Always delete the transient file before writing `04_verification.json`.
