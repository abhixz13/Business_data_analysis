# Runtime Workspace

This directory contains runtime state for the autonomous QBR agent system.

## Structure

```
.agents/runtime/
├── session.json                    # Persistent session state
└── runs/                           # Per-query run workspaces
    └── RUN_<timestamp>_<hash>/     # One per query execution
        ├── 00_request.md           # Original query + metadata
        ├── 01_query_plan.json      # Planner agent output
        ├── 02_data.json            # Analyst agent data output
        ├── 02_insights.json        # Analyst agent insights output
        └── 03_presentation.json    # Presenter agent output
```

## session.json Schema

```json
{
  "session_id": "20260426T225000",
  "active_dataset": "intersight_bookings_2026-04-24",
  "query_history": [
    {
      "run_id": "RUN_20260426T225001_abc123",
      "query": "Show me Q3 bookings by geography",
      "timestamp": "2026-04-26T22:50:01Z",
      "filters_applied": {"IntersightConsumption": "pApp"},
      "dimensions": ["LEVEL_1_NAME"],
      "result_artifact": ".agents/runtime/runs/RUN_20260426T225001_abc123/02_data.json"
    }
  ],
  "learned_mappings": {
    "geo": "LEVEL_1_NAME",
    "geography": "LEVEL_1_NAME"
  }
}
```

## Usage

The `scripts/qbr_runner.py` CLI manages this directory:
- Creates run workspaces
- Loads/updates session state
- Passes context to agent orchestrator

Agents read from and write to the current run directory during execution.
