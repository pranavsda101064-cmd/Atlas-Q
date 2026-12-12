"""FaultSeg acquisition, validation, and YOLO detection preparation."""

from __future__ import annotations

import hashlib
import json
import shutil
import zipfile
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path

import httpx

FAULTSEG_DOI = "10.5281/zenodo.13162335"
FAULTSEG_LABELS_URL = (
    "https://zenodo.org/api/records/13162335/files/Labeled_data_TXT.zip/content"
)
FAULTSEG_LABELS_MD5 = "99a71d1aa571d3424ce8c98a2febb39a"
FAULTSEG_LABELS_SIZE = 34_649_273
FAULTSEG_LABELS_NAME = "Labeled_data_TXT.zip"
CLASS_NAMES = ("Cracks-Scratches", "Discoloration", "Shelling", "Wheel")
SPLITS = ("train", "valid", "test")


def md5sum(path: Path, chunk_size: int = 1024 * 1024) -> str:
    digest = hashlib.md5()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(chunk_size), b""):
            digest.update(chunk)
    return digest.hexdigest()


def sha256sum(path: Path, chunk_size: int = 1024 * 1024) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(chunk_size), b""):
            digest.update(chunk)
    return digest.hexdigest()


def download_labels_zip(destination: Path, force: bool = False) -> Path:
    """Download the FaultSeg Roboflow TXT export and verify its MD5 checksum."""
    destination = destination.resolve()
    destination.parent.mkdir(parents=True, exist_ok=True)
    if destination.exists() and not force:
        actual = md5sum(destination)
        if actual != FAULTSEG_LABELS_MD5:
            raise ValueError(
                f"existing file checksum mismatch: expected {FAULTSEG_LABELS_MD5}, got {actual}"
            )
        return destination

    partial = destination.with_suffix(destination.suffix + ".part")
    with httpx.stream("GET", FAULTSEG_LABELS_URL, follow_redirects=True, timeout=120.0) as response:
        response.raise_for_status()
        with partial.open("wb") as handle:
            for chunk in response.iter_bytes(1024 * 1024):
                handle.write(chunk)
    actual = md5sum(partial)
    if actual != FAULTSEG_LABELS_MD5:
        partial.unlink(missing_ok=True)
        raise ValueError(f"download checksum mismatch: expected {FAULTSEG_LABELS_MD5}, got {actual}")
    partial.replace(destination)
    return destination


def extract_labels_zip(archive: Path, destination: Path, force: bool = False) -> Path:
    destination = destination.resolve()
    marker = destination / "data.yaml"
    if marker.exists() and not force:
        return destination
    destination.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(archive) as handle:
        handle.extractall(destination)
    return destination


def parse_label_line(line: str) -> tuple[int, float, float, float, float] | None:
    """Convert a YOLO polygon or box line into a normalized detection box."""
    parts = line.split()
    if len(parts) < 5:
        return None
    try:
        class_id = int(parts[0])
        values = [float(value) for value in parts[1:]]
    except ValueError:
        return None
    if class_id < 0 or class_id >= len(CLASS_NAMES):
        return None
    if len(values) == 4:
        cx, cy, width, height = values
    elif len(values) >= 6 and len(values) % 2 == 0:
        xs = values[0::2]
        ys = values[1::2]
        x_min, x_max = min(xs), max(xs)
        y_min, y_max = min(ys), max(ys)
        width = x_max - x_min
        height = y_max - y_min
        cx = (x_min + x_max) / 2
        cy = (y_min + y_max) / 2
    else:
        return None

    x_min = max(0.0, cx - width / 2)
    y_min = max(0.0, cy - height / 2)
    x_max = min(1.0, cx + width / 2)
    y_max = min(1.0, cy + height / 2)
    width = x_max - x_min
    height = y_max - y_min
    if width <= 0.0 or height <= 0.0:
        return None
    return class_id, (x_min + x_max) / 2, (y_min + y_max) / 2, width, height


def convert_split(
    source_root: Path,
    destination_root: Path,
    split: str,
) -> dict[str, object]:
    source_images = source_root / split / "images"
    source_labels = source_root / split / "labels"
    destination_images = destination_root / split / "images"
    destination_labels = destination_root / split / "labels"
    destination_images.mkdir(parents=True, exist_ok=True)
    destination_labels.mkdir(parents=True, exist_ok=True)

    class_counts: Counter[int] = Counter()
    converted_boxes = 0
    skipped_lines = 0
    empty_labels = 0
    images = sorted(
        path
        for path in source_images.iterdir()
        if path.is_file() and path.suffix.lower() in {".jpg", ".jpeg", ".png"}
    )
    for image_path in images:
        label_path = source_labels / f"{image_path.stem}.txt"
        output_lines: list[str] = []
        if label_path.exists():
            for line in label_path.read_text(encoding="utf-8").splitlines():
                parsed = parse_label_line(line)
                if parsed is None:
                    if line.strip():
                        skipped_lines += 1
                    continue
                class_id, cx, cy, width, height = parsed
                class_counts[class_id] += 1
                converted_boxes += 1
                output_lines.append(
                    f"{class_id} {cx:.6f} {cy:.6f} {width:.6f} {height:.6f}"
                )
        if not output_lines:
            empty_labels += 1
        shutil.copy2(image_path, destination_images / image_path.name)
        (destination_labels / f"{image_path.stem}.txt").write_text(
            "\n".join(output_lines) + ("\n" if output_lines else ""),
            encoding="utf-8",
        )

    return {
        "images": len(images),
        "boxes": converted_boxes,
        "empty_labels": empty_labels,
        "skipped_lines": skipped_lines,
        "class_counts": {
            CLASS_NAMES[class_id]: class_counts.get(class_id, 0)
            for class_id in range(len(CLASS_NAMES))
        },
    }


def write_dataset_yaml(destination_root: Path) -> Path:
    yaml_path = destination_root / "faultseg-detection.yaml"
    lines = [
        f"path: {destination_root.resolve().as_posix()}",
        "train: train/images",
        "val: valid/images",
        "test: test/images",
        "",
        f"nc: {len(CLASS_NAMES)}",
        "names:",
        *[f"  {index}: {name}" for index, name in enumerate(CLASS_NAMES)],
        "",
    ]
    yaml_path.write_text("\n".join(lines), encoding="utf-8")
    return yaml_path


def build_detection_dataset(source_root: Path, destination_root: Path) -> dict[str, object]:
    source_root = source_root.resolve()
    destination_root = destination_root.resolve()
    if not (source_root / "data.yaml").exists():
        raise FileNotFoundError(f"missing source data.yaml under {source_root}")
    destination_root.mkdir(parents=True, exist_ok=True)

    split_stats = {
        split: convert_split(source_root, destination_root, split) for split in SPLITS
    }
    yaml_path = write_dataset_yaml(destination_root)
    total_images = sum(int(stats["images"]) for stats in split_stats.values())
    total_boxes = sum(int(stats["boxes"]) for stats in split_stats.values())
    manifest = {
        "name": "faultseg",
        "version": "roboflow-v3-txt",
        "doi": FAULTSEG_DOI,
        "license": "CC BY 4.0",
        "source": "https://zenodo.org/records/13162335",
        "source_archive_md5": FAULTSEG_LABELS_MD5,
        "generated_at": datetime.now(UTC).isoformat(),
        "task": "detect",
        "classes": list(CLASS_NAMES),
        "splits": split_stats,
        "total_images": total_images,
        "total_boxes": total_boxes,
        "yaml": yaml_path.name,
        "yaml_sha256": sha256sum(yaml_path),
        "note": "Polygon and box labels were converted to normalized YOLO detection boxes.",
    }
    manifest_path = destination_root / "manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return manifest
