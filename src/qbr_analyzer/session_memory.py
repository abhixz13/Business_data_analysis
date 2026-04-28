"""Session-scoped memory for learned term→column mappings (persisted, thread-safe)."""

from __future__ import annotations

import json
import threading
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, Optional


def _find_project_root(start: Optional[Path] = None) -> Path:
    """Locate repo root using `.agents/datasets/dataset_registry.json` or CWD."""
    import os

    env = os.environ.get("QBR_PROJECT_ROOT")
    if env:
        return Path(env).resolve()
    cur = (start or Path.cwd()).resolve()
    for path in [cur, *cur.parents]:
        if (path / ".agents" / "datasets" / "dataset_registry.json").exists():
            return path
    return cur


def _session_file_path(project_root: Optional[Path] = None) -> Path:
    root = _find_project_root(project_root)
    return root / ".session" / "learned_mappings.json"


@dataclass
class SessionMemory:
    """Notebook-friendly session state with learned alias mappings."""

    dataset_name: str
    learned_mappings: Dict[str, str] = field(default_factory=dict)
    session_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    timestamp: str = field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )
    _lock: threading.RLock = field(
        default_factory=threading.RLock, init=False, repr=False, compare=False
    )

    @classmethod
    def create_new(cls, dataset_name: str = "notebook") -> SessionMemory:
        """Return a fresh session (aligned with notebook ``Run Once`` setup)."""
        return cls(dataset_name=dataset_name)

    def learn_mapping(self, term: str, column: str) -> None:
        """Remember that *term* maps to *column* (normalized by lowercasing *term*)."""
        key = term.strip().lower()
        if not key or not column.strip():
            return
        with self._lock:
            self.learned_mappings[key] = column.strip()
            self.timestamp = datetime.now(timezone.utc).isoformat()

    def get_mapping(self, term: str) -> Optional[str]:
        """Return a learned column for *term*, if any."""
        key = term.strip().lower()
        if not key:
            return None
        with self._lock:
            return self.learned_mappings.get(key)

    def save_session(self, project_root: Optional[Path] = None) -> Path:
        """Persist session metadata and mappings to `.session/learned_mappings.json`."""
        path = _session_file_path(project_root)
        path.parent.mkdir(parents=True, exist_ok=True)
        with self._lock:
            payload = {
                "dataset_name": self.dataset_name,
                "session_id": self.session_id,
                "timestamp": self.timestamp,
                "learned_mappings": dict(self.learned_mappings),
            }
        path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        return path


def save_session(
    session: SessionMemory, project_root: Optional[Path] = None
) -> Path:
    """Persist *session* to ``.session/learned_mappings.json`` (thread-safe)."""
    return session.save_session(project_root=project_root)


def load_session(
    dataset_name: str,
    *,
    project_root: Optional[Path] = None,
    merge_path: Optional[Path] = None,
) -> SessionMemory:
    """
    Load persisted mappings for *dataset_name* if present; otherwise return a new session.

    If the file exists but ``dataset_name`` differs, mappings are still loaded (caller may
    reset); timestamps are preserved from disk when merging.
    """
    path = merge_path or _session_file_path(project_root)
    if not path.is_file():
        return SessionMemory(dataset_name=dataset_name)

    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return SessionMemory(dataset_name=dataset_name)

    if not isinstance(raw, dict):
        return SessionMemory(dataset_name=dataset_name)

    mappings = raw.get("learned_mappings")
    if not isinstance(mappings, dict):
        mappings = {}

    cleaned: Dict[str, str] = {}
    for k, v in mappings.items():
        if isinstance(k, str) and isinstance(v, str):
            cleaned[k.lower()] = v

    mem = SessionMemory(
        dataset_name=str(raw.get("dataset_name", dataset_name) or dataset_name),
        learned_mappings=cleaned,
        session_id=str(raw.get("session_id") or str(uuid.uuid4())),
        timestamp=str(
            raw.get("timestamp") or datetime.now(timezone.utc).isoformat()
        ),
    )
    # Align with current dataset name if file was from another dataset
    mem.dataset_name = dataset_name
    return mem
