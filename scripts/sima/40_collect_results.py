from __future__ import annotations

import argparse
from collections import Counter
from pathlib import Path
from typing import Any

from atlasq.sima.common import read_json, utc_now, write_json


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Collect ATLAS-Q SiMa handoff records.")
    parser.add_argument("--root", type=Path, default=Path("artifacts/sima"))
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("artifacts/sima/handoff_summary.json"),
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    root = args.root.resolve()
    output = args.output.resolve()
    errors: list[str] = []

    audit_paths = sorted(
        (root / "audit").glob("devkit_audit_*.json"),
        key=lambda path: path.stat().st_mtime,
    )
    setup_path = root / "setup.json"
    compile_paths = sorted((root / "compile").glob("*/compile_request.json"))
    mock_paths = sorted((root / "compile").glob("*/mock_compile_manifest.json"))
    benchmark_paths = sorted((root / "benchmark").glob("*/benchmark_record.json"))

    audits = []
    for path in audit_paths:
        try:
            payload = read_json(path)
        except (OSError, ValueError) as exc:
            errors.append(f"{path}: {exc}")
            continue
        audits.append(
            {
                "path": str(path),
                "created_at": payload.get("created_at"),
                "read_only": payload.get("read_only"),
            }
        )

    setup = None
    if setup_path.is_file():
        try:
            payload = read_json(setup_path)
        except (OSError, ValueError) as exc:
            errors.append(f"{setup_path}: {exc}")
        else:
            setup = {
                "path": str(setup_path),
                "status": payload.get("status"),
                "sdk_dir": payload.get("sdk_dir"),
                "verification": payload.get("verification"),
            }

    compiles = []
    for path in compile_paths:
        try:
            payload = read_json(path)
        except (OSError, ValueError) as exc:
            errors.append(f"{path}: {exc}")
            continue
        compiles.append(
            {
                "path": str(path),
                "experiment": payload.get("experiment"),
                "status": payload.get("status"),
                "provenance": payload.get("provenance"),
                "mpk": payload.get("mpk", []),
            }
        )

    benchmarks = []
    for path in benchmark_paths:
        try:
            payload = read_json(path)
        except (OSError, ValueError) as exc:
            errors.append(f"{path}: {exc}")
            continue
        benchmarks.append(
            {
                "path": str(path),
                "name": payload.get("name"),
                "status": payload.get("status"),
                "provenance": payload.get("provenance"),
                "metrics_source": payload.get("metrics_source"),
                "mpk": payload.get("mpk"),
            }
        )

    mocks = []
    for path in mock_paths:
        try:
            payload = read_json(path)
        except (OSError, ValueError) as exc:
            errors.append(f"{path}: {exc}")
            continue
        mocks.append(
            {
                "path": str(path),
                "experiment": payload.get("experiment"),
                "status": payload.get("status"),
                "provenance": payload.get("provenance"),
            }
        )

    warnings: list[str] = []
    compile_statuses = Counter(str(item.get("status")) for item in compiles)
    benchmark_statuses = Counter(str(item.get("status")) for item in benchmarks)
    measured = [item for item in benchmarks if item.get("provenance") == "measured_hardware"]
    if not measured:
        warnings.append(
            "No benchmark record has provenance=measured_hardware. "
            "Do not claim Modalix performance yet."
        )
    if compile_statuses.get("prepared") and not any(item.get("mpk") for item in compiles):
        warnings.append("Compile requests are prepared but no compiler run has produced an MPK yet.")
    if compile_statuses.get("succeeded") and not benchmarks:
        warnings.append("A compile succeeded but no benchmark record exists.")
    if compile_statuses.get("failed"):
        warnings.append("At least one compile record failed.")
    if benchmark_statuses.get("failed"):
        warnings.append("At least one benchmark record failed.")
    if mocks:
        warnings.append("Mock compile manifests are present and are not hardware evidence.")

    summary: dict[str, Any] = {
        "stage": "sima_handoff_summary",
        "generated_at": utc_now(),
        "root": str(root),
        "latest_audit": audits[-1] if audits else None,
        "setup": setup,
        "compiles": compiles,
        "mocks": mocks,
        "benchmarks": benchmarks,
        "counts": {
            "audits": len(audits),
            "compiles": len(compiles),
            "compile_statuses": dict(compile_statuses),
            "mock_compiles": len(mocks),
            "benchmark_records": len(benchmarks),
            "benchmark_statuses": dict(benchmark_statuses),
            "measured_hardware_benchmarks": len(measured),
        },
        "warnings": warnings,
        "errors": errors,
        "note": "This summary never fabricates hardware results.",
    }
    write_json(output, summary)
    print(f"handoff summary: {output}")
    print(f"counts: {summary['counts']}")
    for warning in warnings:
        print(f"warning: {warning}")
    for error in errors:
        print(f"error: {error}")


if __name__ == "__main__":
    main()
