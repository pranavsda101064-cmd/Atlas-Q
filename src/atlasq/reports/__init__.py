"""Evidence-preserving report rendering.

Reports are a *view* of imported bundles, never a new source of truth. Every
renderer repeats the provenance label and the bundle's own limitations so an
exported file cannot be mistaken for stronger evidence than the database holds.
"""

from __future__ import annotations

import csv
import hashlib
import html
import io
import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from atlasq.benchmarks.importing import EVIDENCE_ORDER
from atlasq.db.models import BenchmarkRun, CompilationRun, Experiment

REPORT_FORMATS = ("json", "markdown", "csv", "html")
REPORT_VERSION = "atlasq.report/v1"

EVIDENCE_CLAIMS = {
    "measured_hardware": "Measured on attested Modalix hardware.",
    "measured_desktop": "Desktop reference measurement; not Modalix hardware evidence.",
    "simulated": "Simulated only; never hardware evidence.",
    "mock": "Mock placeholder; never hardware evidence.",
    "unavailable": "Unavailable; no measurement exists.",
    "unsupported": "Unsupported by the installed toolchain; no measurement exists.",
}

_LATENCY_FIELDS = (
    ("p50_ms", "p50 (ms)"),
    ("p95_ms", "p95 (ms)"),
    ("p99_ms", "p99 (ms)"),
    ("mean_ms", "mean (ms)"),
    ("std_ms", "std (ms)"),
    ("min_ms", "min (ms)"),
    ("max_ms", "max (ms)"),
    ("count", "samples"),
)


def _fmt(value: float | int | None, digits: int = 2) -> str:
    if value is None:
        return "n/a"
    if isinstance(value, int):
        return str(value)
    return f"{value:.{digits}f}"


def _run_row(run: BenchmarkRun, experiment_name: str, bundle_sha256: str | None) -> dict[str, Any]:
    raw = run.raw_json or {}
    metrics = run.metrics_json or {}
    latency = metrics.get("latency") or {}
    throughput = metrics.get("throughput") or {}
    power = metrics.get("power") or {}
    row: dict[str, Any] = {
        "run_id": raw.get("run_id") or run.id,
        "record_id": run.id,
        "experiment": raw.get("experiment") or experiment_name,
        "provenance": run.provenance,
        "device": (raw.get("device") or {}).get("name") or run.device,
        "device_kind": (raw.get("device") or {}).get("kind", "unknown"),
        "runtime": run.runtime,
        "precision": raw.get("precision", "n/a"),
        "model_sha256": (raw.get("model") or {}).get("sha256"),
        "bundle_sha256": bundle_sha256,
        "fps": throughput.get("fps"),
        "power_status": power.get("status", "unavailable"),
        "power_watts": power.get("watts"),
        "created_at": raw.get("created_at"),
        "limitations": list(raw.get("limitations") or []),
    }
    for key, _label in _LATENCY_FIELDS:
        row[key] = latency.get(key)
    return row


def _bundle_sha(run: BenchmarkRun) -> str | None:
    metrics = run.metrics_json or {}
    value = metrics.get("bundle_sha256") or (run.raw_json or {}).get("bundle_sha256")
    return value if isinstance(value, str) else None


def build_report_payload(
    runs: list[BenchmarkRun],
    experiments: list[Experiment],
    compilations: list[CompilationRun],
    *,
    title: str = "ATLAS-Q benchmark report",
) -> dict[str, Any]:
    experiment_names = {experiment.id: experiment.name for experiment in experiments}
    rows = [
        _run_row(run, experiment_names.get(run.experiment_id or "", "n/a"), _bundle_sha(run))
        for run in runs
    ]
    rows.sort(
        key=lambda row: (
            -EVIDENCE_ORDER.get(str(row["provenance"]), 0),
            str(row["experiment"]),
            str(row["run_id"]),
        )
    )

    hardware_runs = [row for row in rows if row["provenance"] == "measured_hardware"]
    desktop_runs = [row for row in rows if row["provenance"] == "measured_desktop"]
    compilations_with_mpk = [run for run in compilations if run.mpk_path]

    limitations: list[str] = []
    if not hardware_runs:
        limitations.append(
            "No measured_hardware runs exist. Every number in this report is reference "
            "evidence only and must not be presented as Modalix performance."
        )
    if desktop_runs:
        limitations.append(
            f"{len(desktop_runs)} run(s) are desktop measurements (measured_desktop)."
        )
    if not compilations_with_mpk:
        limitations.append(
            "No compiled MPK artifact is recorded, so no compilation or deployment claim is "
            "supported by this report."
        )
    for run in compilations:
        if not run.mpk_path and run.provenance in {"mock", "unavailable"}:
            limitations.append(
                f"Compile record {run.name!r} is {run.provenance}; it is not compiler output."
            )

    return {
        "schema_version": REPORT_VERSION,
        "generated_at": datetime.now(UTC).isoformat(),
        "title": title,
        "summary": {
            "runs": len(rows),
            "measured_hardware": len(hardware_runs),
            "measured_desktop": len(desktop_runs),
            "experiments": len(experiments),
            "compile_records": len(compilations),
            "mpk_artifacts": len(compilations_with_mpk),
        },
        "runs": rows,
        "compilations": [
            {
                "name": run.name,
                "status": run.status,
                "provenance": run.provenance,
                "target": run.target,
                "mpk_path": run.mpk_path,
                "mpk_sha256": run.mpk_sha256,
                "command": run.command,
                "log_path": run.log_path,
            }
            for run in compilations
        ],
        "limitations": limitations,
    }


def render_json(payload: dict[str, Any]) -> str:
    return json.dumps(payload, indent=2, sort_keys=True) + "\n"


def render_csv(payload: dict[str, Any]) -> str:
    columns = [
        "experiment",
        "run_id",
        "provenance",
        "device",
        "device_kind",
        "runtime",
        "precision",
        *(label for _key, label in _LATENCY_FIELDS),
        "fps",
        "power_status",
        "power_watts",
        "model_sha256",
        "bundle_sha256",
        "created_at",
    ]
    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow(columns)
    for row in payload["runs"]:
        writer.writerow([_csv_value(row.get(column)) for column in columns])
    writer.writerow([])
    writer.writerow(["limitations"])
    for note in payload["limitations"]:
        writer.writerow([note])
    return buffer.getvalue()


def _csv_value(value: Any) -> Any:
    if value is None:
        return ""
    if isinstance(value, float):
        return f"{value:.4f}"
    return value


def render_markdown(payload: dict[str, Any]) -> str:
    summary = payload["summary"]
    lines = [
        f"# {payload['title']}",
        "",
        f"Generated: {payload['generated_at']}",
        "",
        "## Summary",
        "",
        "| Metric | Value |",
        "| --- | --- |",
        f"| Benchmark runs | {summary['runs']} |",
        f"| measured_hardware runs | {summary['measured_hardware']} |",
        f"| measured_desktop runs | {summary['measured_desktop']} |",
        f"| Experiments | {summary['experiments']} |",
        f"| Compile records | {summary['compile_records']} |",
        f"| MPK artifacts | {summary['mpk_artifacts']} |",
        "",
        "## Runs",
        "",
    ]
    if payload["runs"]:
        lines += [
            "| Experiment | Provenance | Device | Runtime | p50 | p95 | p99 | FPS | Power |",
            "| --- | --- | --- | --- | --- | --- | --- | --- | --- |",
        ]
        for row in payload["runs"]:
            lines.append(
                "| {experiment} | {provenance} | {device} | {runtime} | {p50} | {p95} | {p99} "
                "| {fps} | {power} |".format(
                    experiment=row["experiment"],
                    provenance=row["provenance"],
                    device=row["device"],
                    runtime=row["runtime"],
                    p50=_fmt(row.get("p50_ms")),
                    p95=_fmt(row.get("p95_ms")),
                    p99=_fmt(row.get("p99_ms")),
                    fps=_fmt(row.get("fps"), 1),
                    power=row["power_status"],
                )
            )
        lines += ["", "### Per-run evidence", ""]
        for row in payload["runs"]:
            lines.append(f"- **{row['experiment']}** ({row['run_id']})")
            lines.append(f"  - Provenance: `{row['provenance']}` — {EVIDENCE_CLAIMS[row['provenance']]}")
            lines.append(f"  - Model SHA256: `{row['model_sha256'] or 'n/a'}`")
            lines.append(f"  - Bundle SHA256: `{row['bundle_sha256'] or 'n/a'}`")
            for note in row["limitations"]:
                lines.append(f"  - Limitation: {note}")
    else:
        lines.append("No benchmark runs are recorded.")

    lines += ["", "## Compilation", ""]
    if payload["compilations"]:
        for item in payload["compilations"]:
            lines.append(
                f"- {item['name']}: status `{item['status']}`, provenance `{item['provenance']}`, "
                f"MPK `{item['mpk_path'] or 'none produced'}`"
            )
    else:
        lines.append("No compile records are recorded.")

    lines += ["", "## Limitations", ""]
    if payload["limitations"]:
        lines += [f"- {note}" for note in payload["limitations"]]
    else:
        lines.append("- None recorded.")
    return "\n".join(lines) + "\n"


def render_html(payload: dict[str, Any]) -> str:
    summary = payload["summary"]
    rows = "".join(
        "<tr>"
        f"<td>{html.escape(str(row['experiment']))}</td>"
        f"<td><span class='prov prov-{html.escape(str(row['provenance']))}'>"
        f"{html.escape(str(row['provenance']))}</span></td>"
        f"<td>{html.escape(str(row['device']))}</td>"
        f"<td>{html.escape(str(row['runtime']))}</td>"
        f"<td>{_fmt(row.get('p50_ms'))}</td>"
        f"<td>{_fmt(row.get('p95_ms'))}</td>"
        f"<td>{_fmt(row.get('p99_ms'))}</td>"
        f"<td>{_fmt(row.get('fps'), 1)}</td>"
        f"<td>{html.escape(str(row['power_status']))}</td>"
        "</tr>"
        for row in payload["runs"]
    )
    notes = "".join(f"<li>{html.escape(note)}</li>" for note in payload["limitations"]) or (
        "<li>None recorded.</li>"
    )
    compilations = "".join(
        "<li>"
        f"{html.escape(item['name'])}: status <code>{html.escape(item['status'])}</code>, "
        f"provenance <code>{html.escape(item['provenance'])}</code>, "
        f"MPK <code>{html.escape(item['mpk_path'] or 'none produced')}</code>"
        "</li>"
        for item in payload["compilations"]
    ) or "<li>No compile records.</li>"
    banner = (
        ""
        if summary["measured_hardware"]
        else "<p class='warn'>No measured_hardware runs are present. These numbers are "
        "reference evidence only.</p>"
    )
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>{html.escape(payload["title"])}</title>
<style>
  body {{ font-family: system-ui, sans-serif; margin: 2rem; color: #0f172a; }}
  table {{ border-collapse: collapse; width: 100%; margin: 1rem 0; }}
  th, td {{ border: 1px solid #cbd5e1; padding: .4rem .6rem; text-align: left; font-size: .85rem; }}
  th {{ background: #f1f5f9; }}
  .prov {{ padding: .1rem .5rem; border-radius: 999px; font-size: .75rem; }}
  .prov-measured_hardware {{ background: #d1fae5; }}
  .prov-measured_desktop {{ background: #e0f2fe; }}
  .prov-mock {{ background: #fef3c7; }}
  .prov-simulated {{ background: #ede9fe; }}
  .prov-unavailable, .prov-unsupported {{ background: #e2e8f0; }}
  .warn {{ background: #fef3c7; border: 1px solid #fbbf24; padding: .6rem .8rem; }}
  code {{ font-size: .8rem; }}
</style>
</head>
<body>
<h1>{html.escape(payload["title"])}</h1>
<p>Generated: {html.escape(payload["generated_at"])}</p>
{banner}
<h2>Summary</h2>
<ul>
  <li>Benchmark runs: {summary["runs"]}</li>
  <li>measured_hardware runs: {summary["measured_hardware"]}</li>
  <li>measured_desktop runs: {summary["measured_desktop"]}</li>
  <li>Experiments: {summary["experiments"]}</li>
  <li>Compile records: {summary["compile_records"]}</li>
  <li>MPK artifacts: {summary["mpk_artifacts"]}</li>
</ul>
<h2>Runs</h2>
<table>
<thead><tr><th>Experiment</th><th>Provenance</th><th>Device</th><th>Runtime</th><th>p50</th>
<th>p95</th><th>p99</th><th>FPS</th><th>Power</th></tr></thead>
<tbody>{rows or "<tr><td colspan='9'>No benchmark runs.</td></tr>"}</tbody>
</table>
<h2>Compilation</h2>
<ul>{compilations}</ul>
<h2>Limitations</h2>
<ul>{notes}</ul>
</body>
</html>
"""


RENDERERS = {
    "json": render_json,
    "csv": render_csv,
    "markdown": render_markdown,
    "html": render_html,
}

EXTENSIONS = {"json": "json", "csv": "csv", "markdown": "md", "html": "html"}


def render_report(payload: dict[str, Any], fmt: str) -> str:
    try:
        renderer = RENDERERS[fmt]
    except KeyError as exc:
        raise ValueError(
            f"unsupported report format {fmt!r}; choose from {', '.join(REPORT_FORMATS)}"
        ) from exc
    return renderer(payload)


def write_report(payload: dict[str, Any], fmt: str, output_dir: Path, stem: str) -> Path:
    output_dir.mkdir(parents=True, exist_ok=True)
    destination = output_dir / f"{stem}.{EXTENSIONS[fmt]}"
    destination.write_text(render_report(payload, fmt), encoding="utf-8")
    return destination


def report_bundle_digest(runs: list[BenchmarkRun]) -> str:
    """Stable digest over the canonical bundles included in a report."""
    digest = hashlib.sha256()
    for run in sorted(runs, key=lambda item: item.id):
        raw = json.loads(json.dumps(run.raw_json or {}, sort_keys=True))
        raw.pop("bundle_sha256", None)
        digest.update(
            json.dumps(raw, sort_keys=True, separators=(",", ":")).encode("utf-8")
        )
    return digest.hexdigest()


__all__ = [
    "EVIDENCE_CLAIMS",
    "REPORT_FORMATS",
    "REPORT_VERSION",
    "RENDERERS",
    "build_report_payload",
    "render_csv",
    "render_html",
    "render_json",
    "render_markdown",
    "render_report",
    "report_bundle_digest",
    "write_report",
]
