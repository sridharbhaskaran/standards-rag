"""Project paths: defaults are relative to the standards-rag directory, wherever the clone is."""

from __future__ import annotations

from pathlib import Path

# src/standards_rag/paths.py -> the standards-rag directory (editable install from a clone). A
# non-editable install has no input/ next to it: fall back to the current directory.
_CLONE = Path(__file__).resolve().parents[2]
PROJECT_ROOT = _CLONE if (_CLONE / "input").is_dir() else Path.cwd()


def rel(path) -> str:
    """Path as stored or shown: relative to the standards-rag directory when inside it, else absolute."""
    path = Path(path).resolve()
    try:
        return str(path.relative_to(PROJECT_ROOT))
    except ValueError:
        return str(path)
