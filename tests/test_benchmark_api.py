from __future__ import annotations

import json
from pathlib import Path

from fastapi.testclient import TestClient

from backend.app.main import create_app
from tests.test_benchmarks import desktop_bundle, hardware_bundle


def test_m4_lists_start_empty(client: TestClient) -> None:
    for path in (
        "/api/calibration/sets",
        "/api/quantization/runs",
        "/api/compilation/runs",
        "/api/benchmarks/runs",
        "/api/experiments",
    ):
        response = client.get(path)
        assert response.status_code == 200
        assert response.json() == []


def test_import_bundle_and_dedupe(client: TestClient) -> None:
    payload = {"bundle": desktop_bundle()}
    created = client.post("/api/results/import", json=payload)
    assert created.status_code == 200, created.text
    body = created.json()
    assert body["imported"] is True
    assert body["run"]["provenance"] == "measured_desktop"
    assert body["run"]["metrics_json"]["latency"]["p50_ms"] == 11.5

    duplicate = client.post("/api/results/import", json=payload)
    assert duplicate.status_code == 200
    assert duplicate.json()["imported"] is False
    assert duplicate.json()["run"]["id"] == body["run"]["id"]

    runs = client.get("/api/benchmarks/runs").json()
    assert len(runs) == 1
    experiments = client.get("/api/experiments").json()
    assert len(experiments) == 1
    assert experiments[0]["provenance"] == "measured_desktop"

    fetched = client.get(f"/api/benchmarks/runs/{body['run']['id']}")
    assert fetched.status_code == 200
    assert fetched.json()["raw_json"]["bundle_sha256"] == body["bundle_sha256"]


def test_import_hardware_bundle(client: TestClient) -> None:
    response = client.post("/api/results/import", json={"bundle": hardware_bundle()})
    assert response.status_code == 200, response.text
    run = response.json()["run"]
    assert run["provenance"] == "measured_hardware"
    assert run["metrics_json"]["power"]["status"] == "measured"


def test_import_rejects_invalid_desktop_bundle(client: TestClient) -> None:
    payload = desktop_bundle()
    payload["latency"] = {"samples_ms": [], "count": 0}
    response = client.post("/api/results/import", json={"bundle": payload})
    assert response.status_code == 422


def test_import_rejects_both_sources(client: TestClient) -> None:
    response = client.post(
        "/api/results/import", json={"bundle": desktop_bundle(), "path": "somewhere.json"}
    )
    assert response.status_code == 422


def test_import_bundle_without_evidence_for_hardware(client: TestClient) -> None:
    payload = hardware_bundle()
    payload["attestation"] = {"on_device": False}
    response = client.post("/api/results/import", json={"bundle": payload})
    assert response.status_code == 422


def test_import_bundle_from_confined_path(client: TestClient) -> None:
    settings = client.app.state.settings
    results = Path(settings.artifact_root) / "results" / "manual"
    results.mkdir(parents=True, exist_ok=True)
    bundle_path = results / "desktop.json"
    bundle_path.write_text(json.dumps(desktop_bundle()), encoding="utf-8")

    response = client.post("/api/results/import", json={"path": str(bundle_path)})
    assert response.status_code == 200, response.text
    assert response.json()["imported"] is True


def test_import_rejects_path_outside_roots(client: TestClient, tmp_path: Path) -> None:
    outsider = tmp_path / "outside.json"
    outsider.write_text(json.dumps(desktop_bundle()), encoding="utf-8")
    response = client.post("/api/results/import", json={"path": str(outsider)})
    assert response.status_code == 422
    assert "inside the workspace" in response.json()["detail"]


def test_import_missing_path(client: TestClient) -> None:
    settings = client.app.state.settings
    missing = Path(settings.artifact_root) / "results" / "missing.json"
    response = client.post("/api/results/import", json={"path": str(missing)})
    assert response.status_code == 422


def test_benchmark_run_not_found(client: TestClient) -> None:
    assert client.get("/api/benchmarks/runs/bench_missing").status_code == 404


def test_sync_endpoint_returns_report(client: TestClient, monkeypatch) -> None:
    from backend.app.api import system as system_api

    def fake_sync(session, artifact_root=None):  # noqa: ANN001, ARG001
        return {
            "workspace": ".",
            "artifact_root": str(artifact_root),
            "config_root": "configs/quantization",
            "counts": {"benchmark_runs_imported": 0},
            "warnings": [],
        }

    monkeypatch.setattr(system_api, "sync_workspace", fake_sync)
    response = client.post("/api/system/sync")
    assert response.status_code == 200, response.text
    assert response.json()["counts"]["benchmark_runs_imported"] == 0


def test_app_factory_with_sync_enabled(tmp_path: Path, monkeypatch) -> None:
    from atlasq.config import Settings

    monkeypatch.setattr(
        "backend.app.main.sync_workspace",
        lambda session, artifact_root=None: {  # noqa: ANN001, ARG005
            "workspace": str(tmp_path),
            "artifact_root": str(artifact_root),
            "config_root": str(tmp_path / "configs"),
            "counts": {"benchmark_runs_imported": 0},
            "warnings": [],
        },
    )
    settings = Settings(
        database_url=f"sqlite:///{tmp_path / 'sync.db'}",
        data_root=tmp_path / "data",
        artifact_root=tmp_path / "artifacts",
        sync_on_startup=True,
    )
    app = create_app(settings)
    with TestClient(app) as test_client:
        assert test_client.get("/api/health").status_code == 200
        assert app.state.sync_report is not None
        assert app.state.sync_report["counts"]["benchmark_runs_imported"] == 0
