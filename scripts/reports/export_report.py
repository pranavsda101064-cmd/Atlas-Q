from __future__ import annotations

import argparse
from pathlib import Path

from sqlalchemy import select

from atlasq.config import Settings
from atlasq.db import Database
from atlasq.db.models import BenchmarkRun, CompilationRun, Experiment
from atlasq.reports import (
    REPORT_FORMATS,
    build_report_payload,
    report_bundle_digest,
    write_report,
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Export an evidence-preserving ATLAS-Q report from the local database."
    )
    parser.add_argument(
        "--format",
        action="append",
        choices=REPORT_FORMATS,
        dest="formats",
        help="Report format to write; repeat for several. Defaults to markdown and json.",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("artifacts/reports/latest"),
        help="Directory for the rendered reports.",
    )
    parser.add_argument("--title", default="ATLAS-Q benchmark report")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    formats = args.formats or ["markdown", "json"]
    settings = Settings()
    database = Database(settings.database_url)
    database.create_all()
    with database.session() as session:
        runs = list(session.scalars(select(BenchmarkRun)).all())
        experiments = list(session.scalars(select(Experiment)).all())
        compilations = list(session.scalars(select(CompilationRun)).all())

    payload = build_report_payload(runs, experiments, compilations, title=args.title)
    for fmt in formats:
        destination = write_report(payload, fmt, args.output, "atlasq_report")
        print(f"wrote {destination.as_posix()}")
    print(f"runs={len(runs)} evidence_digest={report_bundle_digest(runs)}")
    for note in payload["limitations"]:
        print(f"limitation: {note}")


if __name__ == "__main__":
    main()
