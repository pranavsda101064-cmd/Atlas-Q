from __future__ import annotations

import json

from atlasq.benchmarks.registry import sync_workspace
from atlasq.config import Settings
from atlasq.db import Database


def main() -> None:
    settings = Settings()
    database = Database(settings.database_url)
    database.create_all()
    with database.session() as session:
        report = sync_workspace(session, artifact_root=settings.artifact_root)
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
