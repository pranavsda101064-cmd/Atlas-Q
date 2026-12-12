from __future__ import annotations

import csv
import io
import json
from pathlib import Path

from fastapi.testclient import TestClient

from atlasq.db import Database
from atlasq.db.models import BenchmarkRun, CompilationRun, Experiment
from atlasq.reports import (
    EVIDENCE_CLAIMS,
    REPORT_VERSION,
    build_report_payload,
    render_csv,
    render_html,
    render_json,
    render_markdown,
    render_report,
    report_bundle_digest,
    write_report,
)
from tests.test_benchmarks import desktop_bundle, hardware_bundle


def _seed(tmp_path: Path) -> Database:
    from atlasq.benchmarks.bundle import validate_bundle
    from atlasq.benchmarks.importing import import_result_bundle

    database = Database(f"sqlite:///{tmp_path / 'report.db'}")
    database.create_all()
    with database.session() as session:
        import_result_bundle(session, validate_bundle(desktop_bundle()))
        import_result_bundle(session, validate_bundle(hardware_bundle()))
        session.add(
            CompilationRun(
                name="mock:demo",
                status="simulated",
                provenance="mock",
                target="SiMa.ai Modalix",
                request_json={},
            )
        )
        session.commit()
    return database


def _payload(database: Database) -> dict:
    with database.session() as session:
        runs = list(session.query(BenchmarkRun).all())
        experiments = list(session.query(Experiment).all())
        compilations = list(session.query(CompilationRun).all())
    return build_report_payload(runs, experiments, compilations)


def test_report_payload_orders_by_evidence(tmp_path: Path) -> None:
    payload = _payload(_seed(tmp_path))
    assert payload["schema_version"] == REPORT_VERSION
    assert payload["summary"]["runs"] == 2
    assert payload["summary"]["measured_hardware"] == 1
    assert payload["summary"]["measured_desktop"] == 1
    assert payload["summary"]["mpk_artifacts"] == 0
    assert [row["provenance"] for row in payload["runs"]] == [
        "measured_hardware",
        "measured_desktop",
    ]
    assert all(row["bundle_sha256"] for row in payload["runs"])
    assert payload["limitations"], "missing MPK must be called out"


def test_report_without_hardware_states_it(tmp_path: Path) -> None:
    from atlasq.benchmarks.bundle import validate_bundle
    from atlasq.benchmarks.importing import import_result_bundle

    database = Database(f"sqlite:///{tmp_path / 'desktop.db'}")
    database.create_all()
    with database.session() as session:
        import_result_bundle(session, validate_bundle(desktop_bundle()))
    payload = _payload(database)
    assert any("No measured_hardware runs" in note for note in payload["limitations"])


def test_render_json_roundtrip(tmp_path: Path) -> None:
    payload = _payload(_seed(tmp_path))
    parsed = json.loads(render_json(payload))
    assert parsed["summary"]["runs"] == 2


def test_render_markdown_contains_provenance_and_limitations(tmp_path: Path) -> None:
    payload = _payload(_seed(tmp_path))
    text = render_markdown(payload)
    assert "# ATLAS-Q benchmark report" in text
    assert "measured_hardware" in text
    assert "| Benchmark runs | 2 |" in text
    assert "## Limitations" in text


def test_render_csv_has_rows_and_limitations(tmp_path: Path) -> None:
    payload = _payload(_seed(tmp_path))
    rows = list(csv.reader(io.StringIO(render_csv(payload))))
    header = rows[0]
    assert "provenance" in header
    limitation_index = next(i for i, row in enumerate(rows) if row[:1] == ["limitations"])
    data_rows = [row for row in rows[1:limitation_index] if row]
    assert len(data_rows) == 2
    assert all(len(row) == len(header) for row in data_rows)
    assert rows[limitation_index + 1 :], "limitations must follow the run table"


def test_render_html_escapes_and_banners(tmp_path: Path) -> None:
    payload = _payload(_seed(tmp_path))
    text = render_html(payload)
    assert "<table>" in text
    assert "prov-measured_hardware" in text
    assert "<script" not in text


def test_render_unknown_format_raises(tmp_path: Path) -> None:
    payload = _payload(_seed(tmp_path))
    try:
        render_report(payload, "pdf")
    except ValueError as exc:
        assert "unsupported report format" in str(exc)
    else:  # pragma: no cover - defensive
        raise AssertionError("expected ValueError")


def test_write_report(tmp_path: Path) -> None:
    payload = _payload(_seed(tmp_path))
    destination = write_report(payload, "markdown", tmp_path / "out", "atlasq_report")
    assert destination.name == "atlasq_report.md"
    assert destination.read_text(encoding="utf-8").startswith("# ATLAS-Q")


def test_evidence_claims_cover_all_provenance(tmp_path: Path) -> None:
    payload = _payload(_seed(tmp_path))
    markdown = render_markdown(payload)
    for row in payload["runs"]:
        assert EVIDENCE_CLAIMS[row["provenance"]] in markdown


def test_bundle_digest_is_stable(tmp_path: Path) -> None:
    database = _seed(tmp_path)
    with database.session() as session:
        runs = list(session.query(BenchmarkRun).all())
        first = report_bundle_digest(runs)
        second = report_bundle_digest(list(reversed(runs)))
    assert first == second
    assert len(first) == 64


def test_report_api_summary_and_export(client: TestClient) -> None:
    created = client.post("/api/results/import", json={"bundle": desktop_bundle()})
    assert created.status_code == 200, created.text

    summary = client.get("/api/reports/summary")
    assert summary.status_code == 200
    body = summary.json()
    assert body["summary"]["runs"] == 1
    assert body["limitations"]

    markdown = client.get("/api/reports/export", params={"format": "markdown"})
    assert markdown.status_code == 200
    assert markdown.headers["content-type"].startswith("text/markdown")
    assert "attachment" in markdown.headers["content-disposition"]
    assert markdown.headers["x-atlasq-report-schema"] == REPORT_VERSION

    for fmt in ("json", "csv", "html"):
        response = client.get("/api/reports/export", params={"format": fmt})
        assert response.status_code == 200, fmt
        assert response.text


def test_report_api_rejects_unknown_format(client: TestClient) -> None:
    response = client.get("/api/reports/export", params={"format": "pdf"})
    assert response.status_code == 422


def test_report_formats(client: TestClient) -> None:
    response = client.get("/api/reports/formats")
    assert response.status_code == 200
    assert response.json() == ["json", "markdown", "csv", "html"]


def test_report_export_writes_artifact(client: TestClient) -> None:
    client.post("/api/results/import", json={"bundle": hardware_bundle()})
    response = client.get("/api/reports/export", params={"format": "json"})
    assert response.status_code == 200
    settings = client.app.state.settings
    reports_dir = Path(settings.artifact_root) / "reports"
    assert list(reports_dir.glob("*.json"))
