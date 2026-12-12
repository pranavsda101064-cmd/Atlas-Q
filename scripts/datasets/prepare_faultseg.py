from __future__ import annotations

import argparse
from pathlib import Path

from atlasq.datasets.faultseg import (
    FAULTSEG_LABELS_NAME,
    build_detection_dataset,
    download_labels_zip,
    extract_labels_zip,
)


def main() -> None:
    parser = argparse.ArgumentParser(description="Prepare FaultSeg for YOLO detection.")
    parser.add_argument("--data-root", type=Path, default=Path("data/faultseg"))
    parser.add_argument("--download", action="store_true")
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()

    data_root: Path = args.data_root
    archive = data_root / FAULTSEG_LABELS_NAME
    if args.download or not archive.exists():
        print(f"downloading {archive}")
        download_labels_zip(archive, force=args.force)
    else:
        print(f"using existing archive {archive}")

    source = extract_labels_zip(archive, data_root / "yolo", force=args.force)
    destination = data_root / "detection"
    manifest = build_detection_dataset(source, destination)
    print(f"destination: {destination}")
    print(f"total images: {manifest['total_images']}")
    print(f"total boxes: {manifest['total_boxes']}")
    for split, stats in manifest["splits"].items():
        print(f"{split}: images={stats['images']} boxes={stats['boxes']}")


if __name__ == "__main__":
    main()
