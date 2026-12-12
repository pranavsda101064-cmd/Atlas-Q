"""Import validated result bundles into the experiment database."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from atlasq.benchmarks.bundle import (
    BenchmarkBundle,
    load_bundle,
    result_bundle_sha256,
)
from atlasq.db.models import BenchmarkRun, Experiment
from atlasq.provenance import Provenance

EVIDENCE_ORDER = {
    Provenance.UNAVAILABLE.value: 0,
    Provenance.UNSUPPORTED.value: 0,
    Provenance.SIMULATED.value: 1,
    Provenance.MOCK.value: 1,
    Provenance.MEASURED_DESKTOP.value: 2,
    Provenance.MEASURED_HARDWARE.value: 3,
}


def _upsert_experiment(session: Session, bundle: BenchmarkBundle) -> Experiment:
    experiment = session.scalar(select(Experiment).where(Experiment.name == bundle.experiment))
    calibration = bundle.config.get("calibration_set")
    if experiment is None:
        experiment = Experiment(
            name=bundle.experiment,
            precision=bundle.precision,
            calibration_method=calibration if isinstance(calibration, str) else None,
            provenance=bundle.provenance.value,
            config_json={
                "result_bundle_schema": bundle.schema_version,
                "last_run_id": bundle.run_id,
            },
        )
        session.add(experiment)
        session.flush()
    else:
        current = EVIDENCE_ORDER.get(experiment.provenance, 0)
        incoming = EVIDENCE_ORDER.get(bundle.provenance.value, 0)
        if incoming >= current:
            experiment.provenance = bundle.provenance.value
        experiment.precision = bundle.precision
        config = dict(experiment.config_json or {})
        config["last_run_id"] = bundle.run_id
        experiment.config_json = config
    return experiment


def import_result_bundle(
    session: Session,
    bundle: BenchmarkBundle,
    *,
    source_path: Path | None = None,
) -> tuple[BenchmarkRun, bool]:
    """Persist a validated bundle. Returns ``(run, created)``.

    Duplicate bundles are detected by canonical hash and are not inserted twice.
    Provenance is stored exactly as validated; it is never upgraded silently.
    """
    digest = result_bundle_sha256(bundle)
    existing_runs = session.scalars(select(BenchmarkRun)).all()
    for run in existing_runs:
        if (run.raw_json or {}).get("bundle_sha256") == digest:
            return run, False

    experiment = _upsert_experiment(session, bundle)
    raw = bundle.model_dump(mode="json")
    raw["bundle_sha256"] = digest
    raw["source_path"] = source_path.as_posix() if source_path is not None else None

    latency = bundle.latency.model_dump(mode="json")
    metrics: dict[str, Any] = {
        "latency": latency,
        "throughput": bundle.throughput.model_dump(mode="json"),
        "stages_ms": raw.get("stages_ms", {}),
        "power": bundle.power.model_dump(mode="json"),
        "accuracy": bundle.accuracy.model_dump(mode="json"),
        "memory": bundle.memory,
        "bundle_sha256": digest,
        "limitations": bundle.limitations,
    }
    device_label = f"{bundle.device.name} ({bundle.device.kind})"
    runtime_label = bundle.runtime + (
        f" {bundle.runtime_version}" if bundle.runtime_version else ""
    )
    run = BenchmarkRun(
        experiment_id=experiment.id,
        device=device_label[:160],
        runtime=runtime_label[:160],
        provenance=bundle.provenance.value,
        metrics_json=metrics,
        raw_json=raw,
    )
    session.add(run)
    session.commit()
    session.refresh(run)
    return run, True


def resolve_import_path(value: str, *, roots: list[Path]) -> Path:
    """Resolve a user-supplied bundle path and keep it inside allowed roots."""
    candidate = Path(value).expanduser()
    if not candidate.is_absolute():
        candidate = roots[0] / candidate
    resolved = candidate.resolve()
    for root in roots:
        try:
            resolved.relative_to(root.resolve())
        except ValueError:
            continue
        return resolved
    raise ValueError("result bundle path must be inside the workspace or artifact root")


def import_bundle_file(
    session: Session,
    path: Path,
    *,
    source_root: Path | None = None,
) -> tuple[BenchmarkRun, bool]:
    bundle = load_bundle(path)
    source = None
    if source_root is not None:
        try:
            source = path.resolve().relative_to(source_root.resolve())
        except ValueError:
            source = path.resolve()
    return import_result_bundle(session, bundle, source_path=source)
