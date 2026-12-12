from __future__ import annotations

import json
from pathlib import Path

from atlasq.deployment import build_checklist, build_readiness, latest_audit, summarize_audit


def audit_root(artifact_root: Path) -> Path:
    return artifact_root / "sima" / "audit"


def write_audit(artifact_root: Path, slug: str, checks: list[dict], read_only: bool = True) -> Path:
    """Write an audit bundle under ``artifact_root/sima/audit``."""
    audit_dir = audit_root(artifact_root)
    audit_dir.mkdir(parents=True, exist_ok=True)
    path = audit_dir / f"devkit_audit_{slug}.json"
    path.write_text(
        json.dumps(
            {
                "created_at": "2026-12-12T06:58:41+00:00",
                "read_only": read_only,
                "checks": checks,
                "sdks": [{"path": "/opt/sima", "exists": False}],
                "python_packages": {"packages": {"sima": "missing", "torch": "2.6.0"}},
                "serial_devices": [],
                "notes": ["read-only"],
            }
        ),
        encoding="utf-8",
    )
    return path


def test_latest_audit_uses_newest_slug(tmp_path: Path):
    write_audit(tmp_path, "20260101T000000Z", [])
    newest = write_audit(tmp_path, "20260202T000000Z", [])
    path, payload = latest_audit(tmp_path / "sima")
    assert path == newest
    assert payload is not None
    assert latest_audit(tmp_path / "missing") == (None, None)


def test_summarize_audit_splits_found_and_missing(tmp_path: Path):
    write_audit(
        tmp_path,
        "20260101T000000Z",
        [
            {"name": "hostname", "exit_code": 0, "stdout": "devkit\n", "stderr": ""},
            {"name": "uname", "exit_code": 127, "stdout": "", "stderr": "not found"},
        ],
    )
    path, payload = latest_audit(tmp_path / "sima")
    summary = summarize_audit(path, payload)
    assert summary is not None
    assert summary["hostname"] == "devkit"
    assert summary["found"] == ["hostname"]
    assert summary["missing"] == ["uname"]
    assert summary["read_only"] is True
    assert summarize_audit(None, None) is None


def test_checklist_states_missing_mpk(tmp_path: Path):
    steps = {step["step"]: step for step in build_checklist(None, 4, 0, 0)}
    assert steps["DevKit audit"]["status"] == "missing"
    assert steps["Compile request"]["status"] == "prepared"
    assert steps["MPK artifact"]["status"] == "requested_no_mpk"
    assert steps["MPK transfer to DevKit"]["status"] == "not_performed"
    assert steps["On-device benchmark"]["status"] == "no_hardware_evidence"


def test_checklist_marks_produced_mpk(tmp_path: Path):
    audit = {"read_only": True, "path": "audit.json"}
    steps = {step["step"]: step for step in build_checklist(audit, 4, 2, 1)}
    assert steps["DevKit audit"]["status"] == "done_read_only"
    assert steps["MPK artifact"]["status"] == "produced"
    assert steps["On-device benchmark"]["status"] == "measured_on_hardware"


def test_readiness_is_not_deployable_without_mpk(tmp_path: Path):
    write_audit(tmp_path, "20260101T000000Z", [{"name": "git", "exit_code": 0}])
    payload = build_readiness(tmp_path, compile_records=4, mpk_artifacts=0, measured_hardware_benchmarks=0)
    assert payload["status"] == "not_deployable"
    assert payload["summary_path"] is None
    assert any("No MPK exists yet" in warning for warning in payload["warnings"])
    assert any("measured_hardware" in warning for warning in payload["warnings"])


def test_readiness_is_deployable_with_mpk(tmp_path: Path):
    payload = build_readiness(tmp_path, compile_records=4, mpk_artifacts=1, measured_hardware_benchmarks=1)
    assert payload["status"] == "ready_to_deploy"
    assert payload["audit"] is None
    assert not any("No MPK exists yet" in warning for warning in payload["warnings"])


def test_readiness_surfaces_handoff_summary_warnings(tmp_path: Path):
    sima = tmp_path / "sima"
    sima.mkdir(parents=True)
    (sima / "handoff_summary.json").write_text(
        json.dumps({"warnings": ["Mock compile manifests are present"]}), encoding="utf-8"
    )
    payload = build_readiness(tmp_path, 0, 0, 0)
    assert payload["summary_path"] is not None
    assert "Mock compile manifests are present" in payload["warnings"]


def test_handoff_summary_broken_json_is_ignored(tmp_path: Path):
    sima = tmp_path / "sima"
    sima.mkdir(parents=True)
    (sima / "handoff_summary.json").write_text("{broken", encoding="utf-8")
    payload = build_readiness(tmp_path, 0, 0, 0)
    assert payload["summary_path"] is not None
    assert payload["status"] == "not_deployable"
