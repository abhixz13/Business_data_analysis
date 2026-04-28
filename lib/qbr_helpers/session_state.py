"""Session state management for autonomous QBR agent system.

Handles persistent query history and conversational context.
Agents may use these or write their own Python.
"""

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional


def load_session(session_file: str | Path = ".agents/runtime/session.json") -> Dict[str, Any]:
    """Load existing session state or create new one.
    
    Args:
        session_file: Path to session.json (default .agents/runtime/session.json)
        
    Returns:
        Session dictionary with schema:
        {
            "session_id": str,
            "active_dataset": str,
            "query_history": List[dict],
            "learned_mappings": Dict[str, str]
        }
    """
    path = Path(session_file)
    
    if path.exists():
        try:
            return json.loads(path.read_text())
        except (json.JSONDecodeError, OSError):
            pass  # Fall through to create new
    
    # Create new session
    return {
        "session_id": datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S"),
        "active_dataset": "intersight_bookings_2026-04-24",
        "query_history": [],
        "learned_mappings": {}
    }


def save_session(session: Dict[str, Any], session_file: str | Path = ".agents/runtime/session.json") -> None:
    """Persist session state to file.
    
    Args:
        session: Session dictionary
        session_file: Path to session.json (default .agents/runtime/session.json)
    """
    path = Path(session_file)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(session, indent=2))


def append_query_history(
    session: Dict[str, Any],
    *,
    run_id: str,
    query: str,
    filters: Optional[Dict[str, Any]] = None,
    dimensions: Optional[List[str]] = None,
    result_artifact: Optional[str] = None
) -> None:
    """Add query entry to session history.
    
    Args:
        session: Session dictionary to update (mutated in place)
        run_id: Unique run identifier
        query: User's natural language query
        filters: Applied filters dict
        dimensions: Dimensions used in query
        result_artifact: Path to result data artifact
    """
    entry = {
        "run_id": run_id,
        "query": query,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "filters_applied": filters or {},
        "dimensions": dimensions or [],
        "result_artifact": result_artifact or ""
    }
    
    session["query_history"].append(entry)
    
    # Keep last 10 queries for context (prevent unbounded growth)
    if len(session["query_history"]) > 10:
        session["query_history"] = session["query_history"][-10:]


def get_recent_queries(session: Dict[str, Any], count: int = 3) -> List[Dict[str, Any]]:
    """Get N most recent queries from history.
    
    Args:
        session: Session dictionary
        count: Number of recent queries to retrieve (default 3)
        
    Returns:
        List of query entries (most recent last)
    """
    history = session.get("query_history", [])
    return history[-count:] if len(history) >= count else history


def learn_mapping(session: Dict[str, Any], term: str, column: str) -> None:
    """Store a term-to-column mapping for future refinement.
    
    Args:
        session: Session dictionary to update (mutated in place)
        term: User's natural language term
        column: Mapped database column name
    """
    key = term.strip().lower()
    if key and column.strip():
        session["learned_mappings"][key] = column.strip()


def get_mapping(session: Dict[str, Any], term: str) -> Optional[str]:
    """Retrieve learned column mapping for a term.
    
    Args:
        session: Session dictionary
        term: Natural language term to look up
        
    Returns:
        Column name if learned, None otherwise
    """
    key = term.strip().lower()
    return session["learned_mappings"].get(key) if key else None
