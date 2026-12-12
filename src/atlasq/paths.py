"""Path portability helpers."""

from __future__ import annotations

from pathlib import Path


def portable_path(path: Path, root: Path | None = None) -> str:
    """Return a repo-relative POSIX path when possible, otherwise an absolute POSIX path."""
    base = (root or Path.cwd()).resolve()
    resolved = path.resolve()
    try:
        return resolved.relative_to(base).as_posix()
    except ValueError:
        return resolved.as_posix()
