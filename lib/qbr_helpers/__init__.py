"""QBR Helper Library - Opt-in utilities for autonomous agent system.

These modules provide helper functions for agents, but agents are free to
write their own Python code instead of using these.

Modules:
    - duckdb_utils: Database connection and query execution
    - artifact_io: JSON artifact reading/writing for inter-agent handoffs
    - session_state: Session memory and query history management
    - notebook_manager: Jupyter notebook programmatic manipulation
"""

__version__ = "1.0.0"

# Explicit exports for clean imports
from lib.qbr_helpers.artifact_io import (
    atomic_write_json,
    ensure_run_dir,
    load_dataframe_json,
    load_json,
    save_dataframe_json,
)
from lib.qbr_helpers.duckdb_utils import (
    connect_db,
    execute_query_simple,
    execute_sql,
    get_row_count,
)
from lib.qbr_helpers.notebook_manager import (
    add_code_cell,
    add_markdown_cell,
    create_empty_notebook,
    execute_notebook_cell,
    find_cells_by_tag,
    load_notebook,
    save_notebook,
)
from lib.qbr_helpers.session_state import (
    append_query_history,
    get_mapping,
    get_recent_queries,
    learn_mapping,
    load_session,
    save_session,
)

__all__ = [
    # artifact_io
    "atomic_write_json",
    "ensure_run_dir",
    "load_dataframe_json",
    "load_json",
    "save_dataframe_json",
    # duckdb_utils
    "connect_db",
    "execute_query_simple",
    "execute_sql",
    "get_row_count",
    # notebook_manager
    "add_code_cell",
    "add_markdown_cell",
    "create_empty_notebook",
    "execute_notebook_cell",
    "find_cells_by_tag",
    "load_notebook",
    "save_notebook",
    # session_state
    "append_query_history",
    "get_mapping",
    "get_recent_queries",
    "learn_mapping",
    "load_session",
    "save_session",
]
