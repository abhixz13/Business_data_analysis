# Manual Test Preparation - HITL Workflow

**Date**: 2026-04-27  
**Status**: Ready for Manual Testing  
**Mode**: Human-in-the-Loop (HITL)

## System Status

✅ **Architecture Clean** - No hardcoded dataset logic  
✅ **Dataset Adapter Implemented** - Declarative patterns in knowledge file  
✅ **SKILL Files Updated** - Reference adapter for LLM reasoning  
✅ **Documentation Complete** - README.md and AGENTS.md updated  

## Test Query

**Query**: "Show me pApp bookings by geography for Q3 FY26"

**Expected Behavior:**
1. Runner generates orchestration prompt
2. Planner Agent reads adapter → generates SQL
3. Analyst Agent executes SQL → generates insights with citations
4. Presenter Agent updates notebook → creates chat summary

## Step-by-Step Test Procedure

### Step 1: Generate Orchestration Prompt

```bash
python3 scripts/qbr_runner.py "Show me pApp bookings by geography for Q3 FY26"
```

**Expected Output:**
```
======================================================================
QBR Analysis Workspace Ready
======================================================================
Run ID:    RUN_<timestamp>_<hash>
Workspace: .agents/runtime/runs/RUN_<timestamp>_<hash>

Next step: In Cursor Agent chat, reference:
  @.agents/runtime/runs/RUN_<timestamp>_<hash>/_orchestration_prompt.md

Expected output:
  - Notebook: notebooks/qbr_interactive_session.ipynb
  - Chat summary with insights + table
======================================================================
```

### Step 2: Invoke Cursor Agent

**In Cursor Agent Chat:**
```
@.agents/runtime/runs/RUN_<timestamp>_<hash>/_orchestration_prompt.md
```

**What the Orchestrator Should Do:**
1. Read the orchestration prompt
2. Invoke Planner Agent (reads `.agents/skills/qbr-query-planner/SKILL.md`)
3. Invoke Analyst Agent (reads `.agents/skills/qbr-sql-analyst/SKILL.md`)
4. Invoke Presenter Agent (reads `.agents/skills/qbr-result-presenter/SKILL.md`)

### Step 3: Verify Artifacts

**Check that files were created:**
```bash
ls -la .agents/runtime/runs/RUN_<timestamp>_<hash>/
```

**Expected Files:**
- `00_request.md` - User query metadata
- `01_query_plan.json` - Planner output with SQL
- `02_data.json` - Query results (should be 3-5 rows for geography query)
- `02_insights.json` - Insights with citations
- `03_presentation.json` - Notebook update metadata

### Step 4: Verify Results

**Check Notebook:**
```bash
# Open notebook
jupyter notebook notebooks/qbr_interactive_session.ipynb
```

**Expected:**
- New markdown cell with query title and insights
- New code cell with embedded data and chart
- Cell should be self-contained (can re-run independently)

**Check Chat Summary:**
- Should appear in Cursor Agent chat
- Must include: fiscal period, source file, row count, insights, table

### Step 5: Verify Data Accuracy

**Expected Results for "pApp bookings by geography for Q3 FY26":**
- EMEA: $1.73M
- Americas: $1.36M
- APJC: $0.10M

**These should match your Excel pivot table values.**

## Troubleshooting

### If Orchestrator Doesn't Respond:
- Check that orchestration prompt was generated correctly
- Verify file path is correct when referencing in chat
- Try regenerating prompt with runner

### If SQL Fails:
- Check `01_query_plan.json` for SQL syntax
- Verify DuckDB cache exists: `ls -lh cache/*.duckdb`
- Check if adapter mappings are correct in knowledge file

### If Insights Missing Citations:
- Check `02_insights.json` for citation objects
- Verify Analyst SKILL instructions are being followed
- Each insight must have all required citation fields

### If Notebook Not Updated:
- Check `03_presentation.json` was created
- Verify notebook file exists and is writable
- Check for Python errors in Presenter execution

## Success Criteria

✅ All 4 artifact files created  
✅ Data matches expected values ($1.73M, $1.36M, $0.10M)  
✅ Insights have complete citations  
✅ Notebook updated with self-contained cell  
✅ Chat summary includes all mandatory metadata  
✅ No hardcoded column names in generated code (LLM used adapter)  

## Next Steps After Successful Test

1. Test conversational refinement: "Now drill into EMEA"
2. Test YoY query: "Show me pApp bookings by geography for Q3 FY26 with YoY"
3. Document any issues or deviations
4. Consider Phase 2 enhancements

---

**Ready to Test**: Execute Step 1 and proceed through the workflow.
