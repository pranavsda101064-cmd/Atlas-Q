from __future__ import annotations

import argparse
from pathlib import Path

from atlasq.benchmarks.importing import import_bundle_file, resolve_import_path
from atlasq.config import Settings
from atlasq.db import Database
from atlasq.paths import repo_root


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Validate and import an ATLAS-Q result bundle into SQLite."
    )
    parser.add_argument("bundle", type=Path, help="Path to a result bundle JSON file")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    settings = Settings()
    root = repo_root()
    path = resolve_import_path(
        str(args.bundle),
        roots=[root, Path(settings.artifact_root).resolve()],
    )
    database = Database(settings.database_url)
    database.create_all()
    with database.session() as session:
        run, created = import_bundle_file(session, path, source_root=root)
    print(f"{'imported' if created else 'already imported'}: {run.id}")
    print(f"provenance: {run.provenance}")
    print(f"device: {run.device}")
    print(f"runtime: {run.runtime}")


if __name__ == "__main__":
    main()
