# Phase 0: Verifier Integration & Presenter Enhancement

**Date**: April 27, 2026  
**Status**: Completed  
**Related Files**: 
- `.agents/skills/qbr-result-presenter/SKILL.md` (modified)
- `.agents/skills/qbr-result-verifier/SKILL.md` (created)
- `scripts/qbr_runner.py` (modified - orchestration prompt now references 4 agents)

---

## Description

Phase 0 establishes the foundation for automated quality assurance in the QBR Analysis System by introducing Agent 4 (Verifier) and enhancing Agent 3 (Presenter) with evidence-based chart strategy patterns. This phase focuses on one-time, human-driven improvements to the Presenter SKILL based on empirical quality warnings detected during initial smoke testing.

## Objective

**Primary Goal**: Reduce chart quality friction and enable future automated feedback loops by:
1. Adding 4 chart strategy patterns to the Presenter SKILL to prevent common quality issues
2. Creating an independent Verifier agent that can detect quality problems and trigger regeneration
3. Establishing the infrastructure for Phase 1+ automated SKILL improvement proposals

**Success Criteria**:
- Presenter SKILL contains 4 new chart patterns with canonical code examples
- Each pattern explicitly prevents a named Verifier WARN rule
- Verifier agent can execute notebooks, reconcile citations, and emit structured verdicts
- System adheres to `PROJECT_GUARDRAILS.md` (no overfitting, no self-modification, human approval gates)

---

## Problem Statement

### Initial Quality Issues (Smoke Test Evidence)

On the initial query run (`RUN_20260428T012405_f0cf60`), the Verifier detected 4 chart quality warnings:

| WARN Rule | Issue | Impact |
|-----------|-------|--------|
| `hierarchy_wrong_chart` | 3-level hierarchy (LEVEL_1→LEVEL_2→CUSTOMER) rendered as horizontal bar with concatenated labels | 75% of plot area consumed by labels; lost drill-down capability |
| `pivot_as_styler` | Numeric pivot rendered as static Styler color-graded HTML | No hover for exact values, no zoom, no download |
| `long_axis_labels` | Axis labels truncated to 35+ chars | Labels ate >50% of plot width |
| `cramped_figure` | Figure height=420px | Crowded labels, legend, modebar; poor readability |

### Root Cause

The Presenter SKILL contained only a thin "Chart Type Selection" section with general guidance (bar, line, pie) but no specific patterns for:
- Hierarchical data structures
- Interactive pivot rendering
- Label-heavy categorical axes
- Dynamic figure sizing based on category count

The SKILL templates (nested_pivot_yoy, hierarchical_table, etc.) used older rendering patterns (Styler color-grading, fixed heights, concatenated labels) that predated the Verifier's quality standards.

---

## Solution Design

### Architecture Principles (Adhering to PROJECT_GUARDRAILS.md)

1. **Human-driven SKILL updates only** (Phase 0)
   - No self-modifying agent loops
   - All changes reviewed and approved by human before commit
   - Verifier proposes, humans decide (Phase 1+ only)

2. **Data shape, not dataset-specific**
   - Patterns trigger on structural properties (≥2 dimensions, numeric pivot, label length)
   - Zero hardcoded dataset column names in new content
   - Generic placeholders only (`primary_dim`, `metric_column`, `label_col`)

3. **LLM-based intelligence preserved**
   - Patterns are declarative knowledge in SKILL.md
   - LLM reads patterns and applies them during code generation
   - No new Python parsing logic or regex

4. **Evidence-driven, not speculative**
   - Each pattern addresses a specific Verifier WARN observed in real runs
   - No preemptive "what if" patterns added

### Phase 0 Scope

**In-scope**:
- Add 4 chart strategy patterns to Presenter SKILL
- Create Verifier agent with execution + citation + chart quality checks
- Wire Verifier into orchestration prompt (4-agent workflow)
- Update README to reflect 4-agent system

**Out-of-scope** (deferred to Phase 1+):
- Verifier→Presenter feedback loop automation
- SKILL proposal queue
- Pattern aggregation across multiple runs
- Hybrid auto-edit with human approval gates

---

## Implementation

### Change 1: Presenter SKILL Enhancement

**File**: `.agents/skills/qbr-result-presenter/SKILL.md`

**Modifications**:

1. **Replaced "Chart Type Selection" section (11 lines)** with **"Chart Strategy by Data Shape" section (103 lines)**
   - Added 4 pattern subsections with structure:
     - Rule statement (when to use this pattern)
     - Why rationale (why the old way was problematic)
     - Canonical code example (generic placeholders only)
     - Verifier rule prevented (explicit mapping)

2. **Pattern 1 — Hierarchy (≥2 nested categorical dimensions)**
   - Use `px.sunburst` or `px.treemap`, NOT horizontal bar with combined labels
   - Prevents: `hierarchy_wrong_chart`
   - Code example uses generic `[primary_dim, secondary_dim, tertiary_dim]` path

3. **Pattern 2 — Numeric Pivot Tables**
   - Use `px.imshow` heatmap, NOT `Styler.background_gradient`
   - Prevents: `pivot_as_styler`
   - Reserves Styler only for non-numeric reference tables

4. **Pattern 3 — Long Categorical Labels**
   - Truncate axis labels to 20 chars; full label in `customdata` for hover
   - Prevents: `long_axis_labels`
   - Code example shows `str.slice(0, 20)` + `hovertemplate` pattern

5. **Pattern 4 — Figure Sizing**
   - Set `height = max(500, 40 × category_count)`, never hard-code <500
   - Prevents: `cramped_figure`
   - Provides canonical formulas for vertical bars, horizontal bars, sunburst/treemap

6. **Added precedence note in Step 2c**
   - 4-line blockquote clarifying that Chart Strategy patterns take precedence over legacy strategy templates

7. **Added 4 new checklist items in Success Checklist**
   - One per pattern, labeled "Chart Strategy Pattern N"
   - Direct mapping for Verifier to audit against

**Lines changed**: ~120 lines added/modified

**Guardrail compliance audit**:
- ✅ No dataset-specific column names in new content
- ✅ No Python parsing logic added
- ✅ Patterns are data-shape-driven (structural, not value-based)
- ✅ LLM-based intelligence (patterns are declarative knowledge)
- ✅ Human-driven (single commit, reviewed before merge)

### Change 2: Verifier Agent Creation

**File**: `.agents/skills/qbr-result-verifier/SKILL.md` (new)

**Structure**:
- **Role**: Independent quality assurance agent (read-only on all artifacts except `04_verification.json`)
- **Severity Model**: FAIL (retry), WARN (note only), INFO, PASS
- **Verification Pipeline** (5 steps, run in order):
  1. Hard Execution Check: `jupyter nbconvert --execute`, parse stderr for errors
  2. Citation Reconciliation: Match insight filters to actual data
  3. Required Artifact + Metadata Check: Validate presence and completeness
  4. Chart Quality Heuristics: Detect 4 patterns from Phase 0 + 4 notebook rendering issues
  5. Insight Quality Heuristics: Check for evidence links, specificity, emoji usage

**Chart Quality Rules** (8 total):
- `hierarchy_wrong_chart`: Query has ≥2 nested categorical dims but uses horizontal bar
- `pivot_as_styler`: Numeric pivot rendered as Styler instead of `px.imshow`
- `long_axis_labels`: Labels >20 chars (estimate based on common patterns)
- `cramped_figure`: Figure height <500px
- `init_notebook_mode_present`: Setup cell calls forbidden `init_notebook_mode`
- `styler_plain_display`: Code uses `display(styler)` instead of `display(HTML(styler.to_html()))`
- `wrong_plotly_renderer`: Renderer not set to `'plotly_mimetype+notebook'`
- `missing_idempotent_tags`: Cells lack `run:{run_id}` tags for idempotent reruns

**Output Contract**: `04_verification.json` with structure:
```json
{
  "verdict": "PASS | PASS_WITH_WARNINGS | FAIL",
  "retry_recommended": bool,
  "retry_attempt": int,
  "checks": { /* 5 check results */ },
  "warnings": [ /* list of WARN-level issues */ ],
  "presenter_retry_feedback": "structured feedback for Presenter on FAIL",
  "chat_summary_addendum_md": "markdown to append on WARN",
  "timestamp": "ISO8601"
}
```

**Retry Loop Contract**:
- Verifier runs after Presenter
- If FAIL and `retry_attempt < 2`: orchestrator re-invokes Presenter with feedback
- If WARN: no retry, warnings surfaced in chat summary
- If PASS: flow complete

**Lines**: 506 lines (new file)

### Change 3: Orchestration Prompt Update

**File**: `scripts/qbr_runner.py`

**Modifications**:
- Updated "Mission" section to coordinate **4 agents** (was 3)
- Added Agent 4 description: Verifier role, inputs, outputs, verdict model
- Added new Critical Rules (7, 8, 9):
  - Rule 7: Verifier is read-only (never modifies notebook/data/insights)
  - Rule 8: No `init_notebook_mode` (hangs Cursor renderer)
  - Rule 9: Styler rendering pattern (`display(HTML(styler.to_html()))`)
- Updated "Agent Skills" list to include `.agents/skills/qbr-result-verifier/SKILL.md`
- Modified "Final Deliverable" to include Verifier verdict in chat summary
- Modified "Failure Handling" to describe Verifier retry loop

**Lines changed**: ~30 lines modified

### Change 4: README Update

**File**: `README.md`

**Modifications**:
- Updated "Overview" section: 3 agents → 4 agents, added enhancement note with doc reference
- Replaced "3-Agent Workflow" section with "4-Agent Workflow"
- Updated Agent 3 description to include chart strategy patterns
- Added Agent 4 description with verdict model and feedback loop
- Updated "Agent Skills" section with detailed Presenter pattern list and full Verifier responsibilities

**Lines changed**: ~50 lines modified

---

## Smoke Test Results

### Pre-Phase 0 Run: RUN_20260428T012405_f0cf60

**Query**: "Show me pApp bookings for last 5 quarters - 2026 Q3 to 2025 Q3 for each Level_2_Name in each Level_1_Name. And identify top 2 customers by pApp bookings in 2026 Q3 for each Level_2_Name in each Level_1_Name."

**Verifier Verdict**: `PASS_WITH_WARNINGS`

**Warnings Detected** (4):
1. `hierarchy_wrong_chart` (cell 3): 3-level hierarchy but uses horizontal bar
2. `pivot_as_styler` (cell 3): Pivot rendered as static HTML table
3. `long_axis_labels` (cell 3): Labels truncated to 35+ chars
4. `cramped_figure` (cell 3): Figure height=420

**Citation Check**: PASS (7 citations skipped due to complex filters, 0 mismatches)

**Execution Check**: PASS (4 cells executed, 0 errors)

**Outcome**: Evidence confirmed the quality issues. Verifier correctly detected all 4 problems the Presenter SKILL was enhanced to prevent.

### Post-Phase 0 Run (Pending User Rerun)

**Expected Outcome**:
- Same query re-executed with updated Presenter SKILL
- Verifier should report `chart_quality: PASS` (0 warnings)
- Visual review should confirm:
  - Sunburst/treemap for 3-level hierarchy (not horizontal bar)
  - `px.imshow` heatmap for 5-quarter pivot (not Styler)
  - Labels truncated to 20 chars with full hover
  - All chart heights ≥500px

---

## Acceptance Criteria

### Phase 0 Completion Checklist

- [x] **SKILL Diff Audit**: 4 pattern sections present, each tied to a Verifier WARN rule
- [x] **Guardrail Compliance**: No dataset-specific names, no Python parsing logic, human-driven
- [x] **Verifier SKILL Created**: 506-line file with 5-step verification pipeline
- [x] **Orchestration Updated**: 4-agent workflow documented in runner prompt
- [x] **README Updated**: System architecture reflects 4 agents with Verifier details
- [x] **No Linter Errors**: All modified files pass markdown/code linters
- [ ] **Visual Rerun Review** (user step): Original query rerun shows improved charts
- [ ] **Verifier PASS on Rerun** (user step): `04_verification.json` reports 0 chart_quality warnings

---

## Phase Roadmap

### Phase 0 (Completed 2026-04-27)
- One-time Presenter SKILL enhancement with 4 chart patterns
- Verifier agent creation with execution + citation + quality checks
- 4-agent orchestration wiring

### Phase 1 (Planned)
- Wire Verifier→Presenter feedback loop for automated retries on FAIL
- Document `presenter_retry_feedback` consumption in Presenter SKILL
- Test feedback loop with intentional failures

### Phase 2 (Planned)
- SKILL Proposal Queue: Verifier writes proposals to `.agents/runtime/skill_proposals/{run_id}.md`
- Human reviews proposals periodically (weekly batch)
- Approved proposals applied manually via normal git workflow

### Phase 3 (Optional)
- Pattern Aggregation: Statistical analysis across N runs
- Surface only high-frequency warnings to human
- Filter one-off aesthetic complaints

### Phase 4 (Conditional, After 2 Weeks Evidence)
- Hybrid Auto-Edit: Verifier proposes → human approves → change applied + git-committed
- Hard cap: 1 SKILL edit per day (not per run)
- Full audit trail via git history

---

## Known Issues & Future Work

### Pre-Existing Tech Debt (Not Phase 0 Scope)

**Location**: `.agents/skills/qbr-result-presenter/SKILL.md` lines 117-477

**Issue**: Legacy strategy templates (`nested_pivot_yoy`, `simple_comparison_yoy`, `hierarchical_table`) and example workflow contain hardcoded dataset-specific column names:
- `LEVEL_1_NAME`, `LEVEL_2_NAME`, `bookings_current`, `bookings_prior`
- `EMEA`, `Americas`, `APJ` in example markdown
- `pApp` in example titles

**Violation**: Guardrail #4 (dataset-specific logic should live in knowledge files, not SKILL)

**Recommendation**: Separate cleanup task to genericize these templates after Phase 1 (Verifier→Presenter feedback loop) is wired, so we can validate the cleanup using the feedback loop itself. This ensures the genericization doesn't break functionality.

### Notebook Rendering Compatibility

**Issue**: Setup cell hardening (no `init_notebook_mode`, Plotly renderer, Styler pattern) works in Cursor/VS Code but may have compatibility issues with:
- Classic Jupyter Notebook frontend
- JupyterLab with older itables versions
- nbviewer static rendering

**Mitigation**: Document renderer requirements in README troubleshooting section. Phase 1+ could add renderer detection logic to conditionally apply patterns.

### Citation Reconciliation Limitations

**Current Behavior**: Verifier skips complex filter citations (multiple OR conditions, computed columns) due to SQL reconstruction complexity.

**Impact**: 7 of 7 insights in smoke test were skipped; only simple single-filter citations are fully reconciled.

**Future Work**: Phase 2+ could enhance citation reconciliation to handle:
- Multi-condition filters (AND/OR)
- Computed column filters (`FISCAL_QUARTER_ID >= X AND <= Y`)
- Aggregation-level citations (top N, percentiles)

---

## Lessons Learned

### What Worked Well

1. **Evidence-driven pattern selection**: Smoke test provided empirical basis for all 4 patterns; no speculative "nice-to-have" features added.

2. **Guardrail adherence**: Explicit audit step caught potential violations early; all new content uses generic placeholders.

3. **Verifier as independent oracle**: Read-only design prevents self-grading problem; Verifier never modifies what it's checking.

4. **Phased rollout**: Phase 0 focuses on minimum viable foundation; defers automation to Phase 1+ when evidence accumulates.

### What Could Be Improved

1. **Template genericization**: Should have cleaned up legacy templates in same commit; now it's deferred tech debt.

2. **Citation reconciliation scope**: Skipped citations reduce Verifier's effectiveness; should have implemented OR-condition handling in Phase 0.

3. **Notebook renderer testing**: Only tested in Cursor; should validate in JupyterLab and classic Notebook before declaring "done".

---

## References

- **PROJECT_GUARDRAILS.md**: Binding architectural principles
- **Verifier Smoke Test**: `.agents/runtime/runs/RUN_20260428T012405_f0cf60/04_verification.json`
- **Original Query Run**: `.agents/runtime/runs/RUN_20260428T012405_f0cf60/`
- **Presenter SKILL**: `.agents/skills/qbr-result-presenter/SKILL.md`
- **Verifier SKILL**: `.agents/skills/qbr-result-verifier/SKILL.md`

---

**Document Status**: Final  
**Next Action**: User rerun of original query to validate Phase 0 improvements  
**Owner**: Cursor Agent Team  
**Approved By**: [User approval pending on visual rerun review]
