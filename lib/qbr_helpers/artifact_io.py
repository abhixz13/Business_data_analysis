"""Artifact I/O utilities for autonomous QBR agent system.

Handles reading and writing JSON artifacts for inter-agent communication.
Agents may use these or write their own Python.
"""

import json
from pathlib import Path
from typing import Any, Dict

import pandas as pd


def atomic_write_json(obj: Dict[str, Any], path: str | Path) -> None:
    """Write JSON object atomically (write to temp, then rename).
    
    Args:
        obj: Dictionary to serialize
        path: Target file path
        
    Example:
        >>> atomic_write_json({"status": "complete"}, "run_dir/01_plan.json")
    """
    target = Path(path)
    temp = target.with_suffix('.tmp')
    
    # Write to temp file
    temp.write_text(json.dumps(obj, indent=2, ensure_ascii=False))
    
    # Atomic rename
    temp.replace(target)


def load_json(path: str | Path) -> Dict[str, Any]:
    """Load JSON artifact from file.
    
    Args:
        path: Path to JSON file
        
    Returns:
        Parsed JSON as dictionary
        
    Raises:
        FileNotFoundError: If file doesn't exist
        json.JSONDecodeError: If file is not valid JSON
    """
    return json.loads(Path(path).read_text())


def save_dataframe_json(
    df: pd.DataFrame, 
    path: str | Path, 
    *, 
    orient: str = 'records',
    date_format: str = 'iso'
) -> None:
    """Save DataFrame as JSON for agent handoff.
    
    Args:
        df: DataFrame to save
        path: Target file path
        orient: JSON orientation (default 'records' for list of dicts)
        date_format: How to format dates (default 'iso' for ISO 8601)
        
    Example:
        >>> save_dataframe_json(df, "run_dir/02_data.json")
    """
    df.to_json(str(path), orient=orient, date_format=date_format, indent=2)


def load_dataframe_json(path: str | Path, *, orient: str = 'records') -> pd.DataFrame:
    """Load DataFrame from JSON artifact.
    
    Args:
        path: Path to JSON file
        orient: JSON orientation (must match what was saved)
        
    Returns:
        DataFrame reconstructed from JSON
        
    Example:
        >>> df = load_dataframe_json("run_dir/02_data.json")
    """
    return pd.read_json(str(path), orient=orient)


def ensure_run_dir(run_id: str, base_dir: str | Path = ".agents/runtime/runs") -> Path:
    """Create run directory if it doesn't exist.
    
    Args:
        run_id: Unique run identifier
        base_dir: Base runs directory (default .agents/runtime/runs)
        
    Returns:
        Path to run directory
    """
    run_dir = Path(base_dir) / run_id
    run_dir.mkdir(parents=True, exist_ok=True)
    return run_dir
