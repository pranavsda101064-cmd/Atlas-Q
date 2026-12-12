"""Training evidence routes."""

from __future__ import annotations

import re
from pathlib import Path

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import FileResponse

from atlasq.config import Settings
from atlasq.datasets.faultseg import CLASS_NAMES
from atlasq.paths import repo_root
from atlasq.training import PLOT_FILES, evaluation_directories, index_training

router = APIRouter(prefix="/api/training", tags=["training"])

# Only these exact filenames may ever be served, in addition to the timestamps.
SAFE_NAME = re.compile(r"^[A-Za-z0-9._-]{1,120}$")
MEDIA_TYPES = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg"}


def _media_type(name: str) -> str:
    return MEDIA_TYPES.get(Path(name).suffix.lower(), "application/octet-stream")


@router.get("/runs")
def list_training_runs(request: Request) -> dict[str, object]:
    settings: Settings = request.app.state.settings
    root = repo_root()
    run_root = root / "runs" / "detect"
    # Evaluation metrics live beside the committed model artifacts; also check the
    # working directory copy that evaluate.py writes when its default is kept.
    directories = evaluation_directories(settings.artifact_root)
    metrics_dir = settings.artifact_root / "models"
    payload = index_training(
        run_root,
        metrics_dir,
        CLASS_NAMES,
        extra_metrics_dirs=tuple(directories),
    )
    payload["checked"] = {
        "run_root_exists": run_root.is_dir(),
        "metrics_dir_exists": any(directory.is_dir() for directory in directories),
    }
    payload["metrics_dirs"] = [directory.as_posix() for directory in directories]
    return payload


@router.get("/runs/plots/{start}-{end}")
def training_plot_span(start: int, end: int) -> FileResponse:
    """Return real training curves for an epoch span.

    ``start-end`` is the same convention the CLI plots use (``start=1, end=50``
    for an inclusive range). No values are interpolated or invented.
    """
    if start < 1 or end < start:
        raise HTTPException(status_code=422, detail="invalid epoch span")
    if end - start > 10_000:
        raise HTTPException(status_code=422, detail="epoch span too large")

    run_root = repo_root() / "runs" / "detect"
    if not run_root.is_dir():
        raise HTTPException(status_code=404, detail="no training runs directory")

    for run_dir in sorted(run_root.iterdir()):
        if not run_dir.is_dir():
            continue
        if not SAFE_NAME.match(run_dir.name):
            continue
        # The same plot names exist under the eval runs; only accept a real run dir.
        if not (run_dir / "args.yaml").is_file() and not (run_dir / "results.csv").is_file():
            continue
        for name in PLOT_FILES:
            candidate = run_dir / name
            if candidate.is_file():
                return FileResponse(candidate, media_type=_media_type(name))
    raise HTTPException(status_code=404, detail="no training plots found")
