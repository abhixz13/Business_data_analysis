# Revert Summary - Back to Original Plan Architecture

**Date**: 2026-04-27  
**Action**: Removed overfitted agent scripts and auto-execution mode

## What Was Removed

### Deleted Files:
1. `scripts/agents/planner.py` - Contained hardcoded query parsing logic
2. `scripts/agents/analyst.py` - Contained hardcoded insight generation logic  
3. `scripts/agents/presenter.py` - Contained hardcoded column detection logic

### Reverted Files:
1. `scripts/qbr_runner.py` - Removed `--auto` mode and subprocess execution
2. `README.md` - Removed auto-execution mode documentation

## Why These Were Removed

These scripts violated the core architecture principle:

> "LLM intelligence is used throughout for query understanding and insight generation; no regex or deterministic NL parsing."

The scripts contained:
- ❌ Hardcoded column names (`LEVEL_1_NAME`, `LEVEL_2_NAME`, `IntersightConsumption`)
- ❌ Hardcoded business logic (geography detection, segment mapping)
- ❌ Hardcoded query parsing (regex patterns for "pApp", "Q3 FY26", etc.)
- ❌ Dataset-specific insight templates

This made the system work **only** for the Intersight bookings dataset and violated the extensibility requirement.

## Current System State

### What Still Works:
- ✅ `scripts/qbr_runner.py` generates orchestration prompts
- ✅ Session management and workspace creation
- ✅ Knowledge file with schema, rules, and templates
- ✅ Helper libraries in `lib/qbr_helpers/` (opt-in utilities)
- ✅ Notebook infrastructure

### What Needs Implementation (Original Plan):
The 3-agent workflow where **Cursor Agents with LLM reasoning**:

1. **Planner Agent**:
   - Reads: Knowledge file + session history + user query
   - Uses: LLM to understand query and generate SQL
   - Outputs: `01_query_plan.json` with SQL and metadata

2. **Analyst Agent**:
   - Reads: `01_query_plan.json`
   - Executes: SQL via DuckDB (using helper functions)
   - Uses: LLM to generate insights from data + insight templates
   - Outputs: `02_data.json` + `02_insights.json`

3. **Presenter Agent**:
   - Reads: `02_*.json` files
   - Uses: LLM to format output
   - Outputs: Updated Jupyter notebook + `03_presentation.json`

## Next Steps

The system is now back to the original architecture where:
- Intelligence = LLM reasoning via Cursor Agents
- Code = Thin executors (SQL execution, file I/O, notebook updates)
- Extensibility = Knowledge files define dataset specifics

To use the system:
```bash
python3 scripts/qbr_runner.py "Your query here"
# Then reference the generated prompt in Cursor Agent chat
@.agents/runtime/runs/RUN_*/orchestration_prompt.md
```

The Cursor Agents will handle the intelligence using the knowledge file as their guide.

## Commitment

Future work will follow `.agents/PROJECT_GUARDRAILS.md`:
- No hardcoded dataset-specific logic in code
- LLM-based understanding via knowledge files
- Extensible architecture over quick demos
- Explicit approval before any deviation
