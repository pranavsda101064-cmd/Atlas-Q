"""Path portability helpers."""

from __future__ import annotations

from pathlib import Path


def repo_root() -> Path:
    """Locate the repository root from this package location."""
    current = Path(__file__).resolve()
    for parent in current.parents:
        if (parent / "pyproject.toml").is_file():
            return parent
    return Path.cwd().resolve()


def portable_path(path: Path, root: Path | None = None) -> str:
    """Return a repo-relative POSIX path when possible, otherwise an absolute POSIX path."""
    base = (root or Path.cwd()).resolve()
    resolved = path.resolve()
    try:
        return resolved.relative_to(base).as_posix()
    except ValueError:
        return resolved.as_posix()
