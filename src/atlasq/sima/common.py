"""Shared helpers for SiMa handoff scripts."""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import yaml


def repo_root() -> Path:
    current = Path(__file__).resolve()
    for parent in current.parents:
        if (parent / "pyproject.toml").is_file():
            return parent
    return Path.cwd()


def utc_now() -> str:
    return datetime.now(UTC).isoformat()


def timestamp_slug() -> str:
    return datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")


def sha256_file(path: Path, chunk_size: int = 1024 * 1024) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(chunk_size), b""):
            digest.update(chunk)
    return digest.hexdigest()


def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


def read_yaml(path: Path) -> dict[str, Any]:
    payload = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(payload, dict):
        raise ValueError(f"expected a mapping in {path}")
    return payload


def resolve_path(path: str | Path, root: Path | None = None) -> Path:
    candidate = Path(path)
    if not candidate.is_absolute():
        candidate = (root or repo_root()) / candidate
    return candidate.resolve()


def portable_path(path: Path) -> str:
    resolved = path.resolve()
    try:
        return resolved.relative_to(repo_root()).as_posix()
    except ValueError:
        return resolved.as_posix()


def validate_sha256(path: Path, expected: str | None) -> str:
    actual = sha256_file(path)
    if expected and actual.lower() != expected.lower():
        raise ValueError(f"sha256 mismatch for {path}: expected {expected}, got {actual}")
    return actual


def find_mpk(root: Path) -> list[Path]:
    patterns = ("*_mpk.tar.gz", "*.mpk.tar.gz", "*.mpk")
    found = {
        path.resolve()
        for pattern in patterns
        for path in root.rglob(pattern)
        if path.is_file()
    }
    return sorted(found)


def command_available(name: str) -> bool:
    return shutil.which(name) is not None


def environment_snapshot(keys: tuple[str, ...]) -> dict[str, str]:
    snapshot = {}
    for key in keys:
        if key not in os.environ:
            continue
        value = os.environ[key]
        if any(token in key.upper() for token in ("TOKEN", "SECRET", "PASSWORD", "KEY")):
            value = "<redacted>"
        snapshot[key] = value
    return snapshot


def run_logged(
    command: str,
    *,
    cwd: Path,
    log_path: Path,
    env: dict[str, str] | None = None,
    timeout: int | None = None,
) -> int:
    log_path.parent.mkdir(parents=True, exist_ok=True)
    try:
        completed = subprocess.run(
            command,
            shell=True,
            cwd=str(cwd),
            env=env,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
        )
    except subprocess.TimeoutExpired as exc:
        log_path.write_text(f"$ {command}\n\nTIMEOUT after {timeout}s\n{exc}\n", encoding="utf-8")
        raise
    log_path.write_text(
        f"$ {command}\n\nexit_code={completed.returncode}\n\n"
        f"--- stdout ---\n{completed.stdout}\n--- stderr ---\n{completed.stderr}\n",
        encoding="utf-8",
    )
    sys.stdout.write(completed.stdout)
    sys.stderr.write(completed.stderr)
    return completed.returncode
