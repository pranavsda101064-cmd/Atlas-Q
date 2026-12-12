from __future__ import annotations

import json
from pathlib import Path

from fastapi.testclient import TestClient

from backend.app.main import create_app


def test_settings_reports_paths_and_masks_secrets(settings):
    settings.sima_ssh_key = "super-secret-key-material"
    settings.sima_remote_enabled = False
    with TestClient(create_app(settings)) as client:
        body = client.get("/api/settings").json()
    assert body["paths"]["database_url"] == settings.database_url
    assert body["database_kind"] == "sqlite"
    assert body["remote_execution"]["sima_remote_enabled"] is False
    # The key material itself must never reach the browser.
    assert body["remote_execution"]["sima_ssh_key"] == "set (25 chars)"
    assert "super-secret-key-material" not in json.dumps(body)


def test_settings_versions_lists_missing_packages(client):
    body = client.get("/api/settings/versions").json()
    assert body["packages"]["fastapi"]
    assert body["packages"]["sima"] is None
    assert "sima" in body["missing"]


def test_deployment_readiness_is_not_deployable_by_default(client):
    body = client.get("/api/deployment/readiness").json()
    assert body["status"] in {"not_deployable", "ready_to_deploy"}
    assert body["mpk_artifacts"] == 0
    assert body["status"] == "not_deployable"
    steps = {step["step"]: step for step in body["checklist"]}
    assert steps["MPK artifact"]["status"] in {"missing", "requested_no_mpk"}
    assert steps["MPK transfer to DevKit"]["status"] == "not_performed"


def test_training_endpoint_without_runs(client):
    body = client.get("/api/training/runs").json()
    assert body["provenance"] == "measured_desktop"
    assert isinstance(body["runs"], list)
    assert isinstance(body["evaluations"], list)
    assert "run_root_exists" in body["checked"]


def test_training_plot_span_validation(client):
    assert client.get("/api/training/runs/plots/0-50").status_code == 422
    assert client.get("/api/training/runs/plots/50-1").status_code == 422
    assert client.get("/api/training/runs/plots/1-99999").status_code == 422
    # Path traversal attempts cannot escape the runs directory.
    escaped = client.get("/api/training/runs/plots/1-50/../../etc/passwd")
    assert escaped.status_code in {404, 422}


def test_training_plot_returns_real_png(tmp_path: Path):
    run_root = Path.cwd() / "runs" / "detect"
    if not run_root.is_dir():
        return
    with TestClient(create_app()) as client:
        response = client.get("/api/training/runs/plots/1-50")
    if response.status_code == 404:
        return
    assert response.status_code == 200
    assert response.headers["content-type"] == "image/png"
    assert response.content[:8] == b"\x89PNG\r\n\x1a\n"
