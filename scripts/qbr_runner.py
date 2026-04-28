#!/usr/bin/env python3
"""
QBR Analysis Runner - Generates orchestration prompts for Cursor Agents.

Usage:
    python scripts/qbr_runner.py "Show me Q3 bookings by geography with YoY"
    python scripts/qbr_runner.py "Now drill into EMEA"  # Uses session memory
"""

import json
import sys
import uuid
from datetime import datetime, timezone
from pathlib import Path

RUNTIME_DIR = Path('.agents/runtime')
SESSION_FILE = RUNTIME_DIR / 'session.json'
RUNS_DIR = RUNTIME_DIR / 'runs'
# Auto-detect active knowledge file
def find_active_knowledge_file() -> Path:
    """Find the knowledge file marked as active: true."""
    datasets_dir = Path('.agents/datasets')
    
    if not datasets_dir.exists():
        raise FileNotFoundError(f"Datasets directory not found: {datasets_dir}")
    
    # Search for knowledge files
    knowledge_files = list(datasets_dir.glob('*_knowledge.md'))
    
    if not knowledge_files:
        raise FileNotFoundError(f"No knowledge files found in {datasets_dir}")
    
    # Find the one marked as active
    for kf in knowledge_files:
        content = kf.read_text()
        if 'active: true' in content:
            return kf
    
    # If no active file, use the most recent by filename
    knowledge_files.sort(reverse=True)
    print(f"⚠️  Warning: No knowledge file marked 'active: true', using most recent: {knowledge_files[0].name}")
    return knowledge_files[0]

KNOWLEDGE_FILE = find_active_knowledge_file()


def load_or_create_session() -> dict:
    """Load existing session state or create new one."""
    if SESSION_FILE.exists():
        try:
            return json.loads(SESSION_FILE.read_text())
        except (json.JSONDecodeError, OSError):
            pass  # Fall through to create new
    
    # Create new session
    return {
        "session_id": datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S"),
        "active_dataset": "intersight_bookings_2026-04-24",
        "query_history": [],
        "learned_mappings": {}
    }


def create_run_workspace(user_query: str, session: dict) -> Path:
    """Create workspace directory for this query run."""
    run_id = f"RUN_{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S')}_{uuid.uuid4().hex[:6]}"
    run_dir = RUNS_DIR / run_id
    run_dir.mkdir(parents=True, exist_ok=True)

    # Write request metadata
    (run_dir / '00_request.md').write_text(
        f"# Query Request\n\n"
        f"**Run ID**: {run_id}\n"
        f"**Session**: {session['session_id']}\n"
        f"**Timestamp**: {datetime.now(timezone.utc).isoformat()}\n\n"
        f"## Query\n{user_query}\n"
    )
    return run_dir


def generate_orchestration_prompt(user_query: str, session: dict, run_dir: Path) -> str:
    """Generate the orchestration prompt for Cursor Agent."""
    recent = session['query_history'][-3:]
    recent_block = ""
    if recent:
        recent_block = "\n## Recent Query Context (use for conversational refinement)\n"
        for q in recent:
            recent_block += (
                f"- Query: `{q['query']}`\n"
                f"  Filters: `{json.dumps(q.get('filters_applied', {}))}`\n"
                f"  Dimensions: `{q.get('dimensions', [])}`\n"
                f"  Result artifact: `{q.get('result_artifact', 'n/a')}`\n"
            )

    return f"""# QBR Analysis Orchestration

**Run ID**: {run_dir.name}
**Workspace**: `{run_dir}`

## User Query
{user_query}
{recent_block}

## Mission
Coordinate 4 specialized Cursor Agents using file-based artifact handoffs:

1. **Planner** -> reads `00_request.md` + knowledge file + recent context
   -> writes `{run_dir}/01_query_plan.json`
2. **Analyst** -> reads `01_query_plan.json`
   -> writes `{run_dir}/02_data.json` + `02_insights.json`
3. **Presenter** -> reads `02_*` artifacts
   -> updates `notebooks/qbr_interactive_session.ipynb`
   -> writes `03_presentation.json` (chat summary)
4. **Verifier** -> reads `02_*`, `03_*`, and the updated notebook
   -> runs `jupyter nbconvert --execute` + citation reconciliation + quality heuristics
   -> writes `{run_dir}/04_verification.json`
   -> on FAIL: triggers ONE Presenter retry with structured feedback (max 2 attempts total)
   -> on WARN: appends notes to chat summary (no retry)

## Critical Rules

1. **Zero regex/deterministic parsing**. Use LLM reasoning for query understanding.
2. **File handoffs only**. Do NOT dump full data as JSON in chat between agents.
   - Agent 2 saves DataFrame as JSON (small results <=1000 rows)
   - Agent 3 loads via `pd.read_json` (NOT embedded in cell — handles nulls correctly)
3. **Use session memory**. Recent queries above provide context for refinement
   ("drill into X", "now show Y", "compare with Q2").
4. **Citation discipline**. Every insight in `02_insights.json` MUST include a `citations` field
   linking back to specific values in the data. Verifier reconciles these.
5. **Mandatory metadata**. Every result must include: fiscal_period, source_file, row_count.
6. **Row count safety**. Planner predicts output row count and applies LIMIT if >1000.
   Analyst enforces hard limit: raises error if SQL returns >1000 rows.
7. **Verifier is read-only**. Never modifies notebook / data / insights — only writes `04_verification.json`.
   Verdict: PASS | PASS_WITH_WARNINGS | FAIL. Only FAIL triggers Presenter retry.
8. **No `init_notebook_mode`**. The Setup cell must NOT call `init_notebook_mode(all_interactive=True)` —
   it hangs Cursor's notebook renderer. Use explicit `itables.show(df)` only.
9. **Styler rendering**. Always use `display(HTML(styler.to_html()))`, never `display(styler)` —
   itables intercepts Styler and raises ValueError under `init_notebook_mode`.

## Agent Skills (read first)
- `.agents/skills/qbr-query-planner/SKILL.md`
- `.agents/skills/qbr-sql-analyst/SKILL.md`
- `.agents/skills/qbr-result-presenter/SKILL.md`
- `.agents/skills/qbr-result-verifier/SKILL.md`

## Knowledge File
`.agents/datasets/{KNOWLEDGE_FILE.name}`

This file contains:
- `validation_rules` (expected row counts, reconciliation queries) - Agent 2 uses these
- `query_templates` (common SQL patterns) - Agent 1 uses these
- `insight_templates` (formatted insight strings) - Agent 2 uses these

## Final Deliverable
- Notebook updated: `notebooks/qbr_interactive_session.ipynb` (cell N)
- Chat summary with: fiscal qualifier, source, row count, insights with citations, link to notebook,
  AND a "✏️ Verifier notes" section if any WARNs were raised
- Update session: append to `query_history` in `{SESSION_FILE}`
- Run dir contains: `00_request.md`, `01_query_plan.json`, `02_data.json` (+ `02_data_*.json`),
  `02_insights.json`, `03_presentation.json`, `04_verification.json`

## Failure Handling
- Planner / Analyst validation failure -> retry once with feedback (max 2 attempts)
- Verifier verdict=FAIL -> Presenter retries ONCE with `presenter_retry_feedback` from Verifier
  (max 2 Presenter attempts total per run). If still FAIL, escalate to user with the
  `04_verification.json` diagnostic.
- Verifier verdict=PASS_WITH_WARNINGS -> ship; surface WARNs in chat summary; no retry.
"""


def main():
    """Entry point for QBR runner."""
    if len(sys.argv) < 2:
        print("Usage: python scripts/qbr_runner.py '<your query>'")
        print('Examples:')
        print('  python scripts/qbr_runner.py "Show me Q3 bookings by geography with YoY"')
        print('  python scripts/qbr_runner.py "Now drill into EMEA"  # Uses session context')
        sys.exit(1)

    user_query = " ".join(sys.argv[1:])

    # Ensure runtime directory exists
    RUNS_DIR.mkdir(parents=True, exist_ok=True)
    
    # Load or create session
    session = load_or_create_session()
    if not SESSION_FILE.exists():
        SESSION_FILE.write_text(json.dumps(session, indent=2))

    # Create run workspace
    run_dir = create_run_workspace(user_query, session)
    
    # Generate orchestration prompt
    prompt = generate_orchestration_prompt(user_query, session, run_dir)
    prompt_file = run_dir / '_orchestration_prompt.md'
    prompt_file.write_text(prompt)

    print("=" * 70)
    print("QBR Analysis Workspace Ready")
    print("=" * 70)
    print(f"Run ID:    {run_dir.name}")
    print(f"Workspace: {run_dir}")
    print(f"\nNext step: In Cursor Agent chat, reference:")
    print(f"  @{prompt_file}")
    print(f"\nExpected output:")
    print(f"  - Notebook: notebooks/qbr_interactive_session.ipynb")
    print(f"  - Chat summary with insights + table")
    print("=" * 70)


if __name__ == '__main__':
    main()
