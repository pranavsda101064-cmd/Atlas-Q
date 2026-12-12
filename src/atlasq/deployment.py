"""Read-only deployment readiness, derived from evidence that already exists on disk.

Nothing here connects to a DevKit, transfers a file, or flashes anything. When a step
has no evidence the status says so instead of guessing.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def _load_json(path: Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None


def latest_audit(sima_root: Path) -> tuple[Path | None, dict[str, Any] | None]:
    audit_dir = sima_root / "audit"
    if not audit_dir.is_dir():
        return None, None
    candidates = sorted(audit_dir.glob("devkit_audit_*.json"))
    if not candidates:
        return None, None
    # Timestamp slug sorts lexicographically, so the last one is the newest.
    path = candidates[-1]
    payload = _load_json(path)
    return path, payload if isinstance(payload, dict) else None


def summarize_audit(path: Path | None, payload: dict[str, Any] | None) -> dict[str, Any] | None:
    if path is None or payload is None:
        return None
    checks = payload.get("checks") or []
    missing = [check["name"] for check in checks if check.get("exit_code") != 0]
    found = [check["name"] for check in checks if check.get("exit_code") == 0]
    hostname_check = next(
        (check for check in checks if check.get("name") == "hostname"), None
    )
    packages = payload.get("python_packages", {}).get("packages", {}) or {}
    return {
        "path": path.as_posix(),
        "created_at": payload.get("created_at"),
        "hostname": (hostname_check or {}).get("stdout", "").strip() or None,
        "os_release": payload.get("os_release") or None,
        "read_only": bool(payload.get("read_only")),
        "checks": checks,
        "found": found,
        "missing": missing,
        "sdks": payload.get("sdks") or [],
        "python_packages": packages,
        "serial_devices": payload.get("serial_devices") or [],
        "notes": payload.get("notes") or [],
    }


def build_checklist(
    audit: dict[str, Any] | None,
    compile_records: int,
    mpk_artifacts: int,
    measured_hardware_benchmarks: int,
) -> list[dict[str, str | None]]:
    """Turn raw counts into explicit, honest step statuses."""
    if audit is None:
        audit_status = "missing"
        audit_evidence = None
    elif audit.get("read_only"):
        audit_status = "done_read_only"
        audit_evidence = audit.get("path")
    else:
        audit_status = "done"
        audit_evidence = audit.get("path")

    if mpk_artifacts > 0:
        mpk_status = "produced"
    elif compile_records > 0:
        mpk_status = "requested_no_mpk"
    else:
        mpk_status = "missing"

    if measured_hardware_benchmarks > 0:
        benchmark_status = "measured_on_hardware"
    else:
        benchmark_status = "no_hardware_evidence"

    return [
        {
            "step": "DevKit audit",
            "status": audit_status,
            "evidence": audit_evidence,
        },
        {
            "step": "Compile request",
            "status": "prepared" if compile_records else "missing",
            "evidence": f"{compile_records} compile record(s)" if compile_records else None,
        },
        {
            "step": "MPK artifact",
            "status": mpk_status,
            "evidence": f"{mpk_artifacts} MPK file(s)" if mpk_artifacts else None,
        },
        {
            "step": "MPK transfer to DevKit",
            "status": "not_performed",
            "evidence": None,
        },
        {
            "step": "On-device benchmark",
            "status": benchmark_status,
            "evidence": (
                f"{measured_hardware_benchmarks} measured_hardware run(s)"
                if measured_hardware_benchmarks
                else None
            ),
        },
    ]


def build_readiness(
    artifact_root: Path,
    compile_records: int,
    mpk_artifacts: int,
    measured_hardware_benchmarks: int,
) -> dict[str, Any]:
    sima_root = artifact_root / "sima"
    summary_path = sima_root / "handoff_summary.json"
    summary = _load_json(summary_path)
    audit_path, audit_payload = latest_audit(sima_root)
    audit = summarize_audit(audit_path, audit_payload)

    warnings: list[str] = []
    if mpk_artifacts == 0:
        warnings.append(
            "No MPK exists yet, so nothing can be deployed. Compile records are requests, not artifacts."
        )
    if measured_hardware_benchmarks == 0:
        warnings.append("No measured_hardware benchmark exists. Do not claim Modalix performance.")
    if audit is not None and audit.get("missing"):
        warnings.append(
            "The last audit ran off the DevKit: "
            f"{len(audit['missing'])} of {len(audit['checks'])} probes failed here."
        )

    status = "ready_to_deploy" if mpk_artifacts > 0 else "not_deployable"
    return {
        "artifact_root": artifact_root.as_posix(),
        "status": status,
        "summary_path": summary_path.as_posix() if summary_path.is_file() else None,
        "audit": audit,
        "compile_records": compile_records,
        "mpk_artifacts": mpk_artifacts,
        "measured_hardware_benchmarks": measured_hardware_benchmarks,
        "checklist": build_checklist(
            audit, compile_records, mpk_artifacts, measured_hardware_benchmarks
        ),
        "warnings": warnings + list((summary or {}).get("warnings") or []),
        "notes": [
            "This page is read-only and never contacts a DevKit.",
            "A compile request is not a compiled model; only a verified MPK counts.",
        ],
    }
