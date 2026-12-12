"""Deterministic calibration set sampling and NHWC export."""

from __future__ import annotations

import hashlib
import json
import random
import shutil
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image

from atlasq.datasets.faultseg import CLASS_NAMES
from atlasq.paths import portable_path

DEFECT_CLASSES = (0, 1, 2)


@dataclass(frozen=True)
class ImageRecord:
    path: Path
    name: str
    sha256: str
    class_counts: dict[int, int]
    brightness: float
    contrast: float

    @property
    def defect_count(self) -> int:
        return sum(self.class_counts.get(class_id, 0) for class_id in DEFECT_CLASSES)

    @property
    def defect_signature(self) -> tuple[int, ...]:
        return tuple(
            class_id for class_id in DEFECT_CLASSES if self.class_counts.get(class_id, 0) > 0
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "sha256": self.sha256,
            "class_counts": {
                CLASS_NAMES[class_id]: self.class_counts.get(class_id, 0)
                for class_id in range(len(CLASS_NAMES))
            },
            "defect_count": self.defect_count,
            "brightness": round(self.brightness, 4),
            "contrast": round(self.contrast, 4),
        }


def sha256_file(path: Path, chunk_size: int = 1024 * 1024) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(chunk_size), b""):
            digest.update(chunk)
    return digest.hexdigest()


def read_class_counts(label_path: Path) -> dict[int, int]:
    counts: Counter[int] = Counter()
    if not label_path.exists():
        return {}
    for line in label_path.read_text(encoding="utf-8").splitlines():
        parts = line.split()
        if not parts:
            continue
        try:
            class_id = int(parts[0])
        except ValueError:
            continue
        if 0 <= class_id < len(CLASS_NAMES):
            counts[class_id] += 1
    return dict(counts)


def image_statistics(path: Path, thumbnail: int = 64) -> tuple[float, float]:
    with Image.open(path) as image:
        gray = image.convert("L").resize((thumbnail, thumbnail))
        array = np.asarray(gray, dtype=np.float32)
    return float(array.mean()), float(array.std())


def load_records(images_dir: Path, labels_dir: Path) -> list[ImageRecord]:
    records: list[ImageRecord] = []
    for path in sorted(images_dir.iterdir()):
        if not path.is_file() or path.suffix.lower() not in {".jpg", ".jpeg", ".png"}:
            continue
        brightness, contrast = image_statistics(path)
        records.append(
            ImageRecord(
                path=path,
                name=path.name,
                sha256=sha256_file(path),
                class_counts=read_class_counts(labels_dir / f"{path.stem}.txt"),
                brightness=brightness,
                contrast=contrast,
            )
        )
    return records


def _fill_remaining(
    selected: list[ImageRecord],
    candidates: list[ImageRecord],
    size: int,
    rng: random.Random,
) -> list[ImageRecord]:
    chosen = {record.name for record in selected}
    remaining = [record for record in candidates if record.name not in chosen]
    rng.shuffle(remaining)
    selected.extend(remaining[: max(0, size - len(selected))])
    return selected[:size]


def select_random_stratified(
    records: list[ImageRecord],
    size: int,
    seed: int = 42,
) -> list[ImageRecord]:
    rng = random.Random(seed)
    strata: dict[tuple[int, ...], list[ImageRecord]] = {}
    for record in records:
        strata.setdefault(record.defect_signature, []).append(record)
    for bucket in strata.values():
        bucket.sort(key=lambda record: record.name)
        rng.shuffle(bucket)

    selected: list[ImageRecord] = []
    keys = sorted(strata)
    while len(selected) < min(size, len(records)) and any(strata[key] for key in keys):
        for key in keys:
            if strata[key] and len(selected) < size:
                selected.append(strata[key].pop())
    return _fill_remaining(selected, records, min(size, len(records)), rng)


def select_defect_heavy(
    records: list[ImageRecord],
    size: int,
    seed: int = 42,
) -> list[ImageRecord]:
    rng = random.Random(seed)
    scored = sorted(
        records,
        key=lambda record: (
            -(3 * record.class_counts.get(0, 0)
              + 4 * record.class_counts.get(1, 0)
              + 2 * record.class_counts.get(2, 0)
              + 0.1 * record.class_counts.get(3, 0)),
            record.name,
        ),
    )
    return _fill_remaining(scored[: min(size, len(scored))], records, min(size, len(records)), rng)


def _quantile_bins(values: list[float], bins: int, label: str) -> dict[str, tuple[float, float]]:
    if not values:
        return {}
    ordered = sorted(values)
    edges = [ordered[min(len(ordered) - 1, int(index * len(ordered) / bins))] for index in range(bins)]
    edges.append(ordered[-1] + 1e-9)
    return {f"{label}{index}": (edges[index], edges[index + 1]) for index in range(bins)}


def select_domain_shift(
    records: list[ImageRecord],
    size: int,
    seed: int = 42,
    brightness_bins: int = 5,
    contrast_bins: int = 3,
) -> list[ImageRecord]:
    rng = random.Random(seed)
    brightness_ranges = _quantile_bins([record.brightness for record in records], brightness_bins, "b")
    contrast_ranges = _quantile_bins([record.contrast for record in records], contrast_bins, "c")
    strata: dict[str, list[ImageRecord]] = {}
    for record in records:
        brightness_bin = next(
            (name for name, (low, high) in brightness_ranges.items() if low <= record.brightness < high),
            "b0",
        )
        contrast_bin = next(
            (name for name, (low, high) in contrast_ranges.items() if low <= record.contrast < high),
            "c0",
        )
        strata.setdefault(f"{brightness_bin}_{contrast_bin}", []).append(record)
    for bucket in strata.values():
        bucket.sort(key=lambda record: record.name)
        rng.shuffle(bucket)

    selected: list[ImageRecord] = []
    keys = sorted(strata)
    while len(selected) < min(size, len(records)) and any(strata[key] for key in keys):
        for key in keys:
            if strata[key] and len(selected) < size:
                selected.append(strata[key].pop())
    return _fill_remaining(selected, records, min(size, len(records)), rng)


def write_nhwc_tensor(
    selected: list[ImageRecord],
    destination: Path,
    imgsz: int = 640,
    dtype: str = "uint8",
) -> dict[str, Any]:
    destination.parent.mkdir(parents=True, exist_ok=True)
    numpy_dtype = np.uint8 if dtype == "uint8" else np.float32
    shape = (len(selected), imgsz, imgsz, 3)
    array = np.lib.format.open_memmap(destination, mode="w+", dtype=numpy_dtype, shape=shape)
    for index, record in enumerate(selected):
        with Image.open(record.path) as image:
            rgb = image.convert("RGB").resize((imgsz, imgsz))
            values = np.asarray(rgb, dtype=np.uint8)
        if dtype == "float32":
            values = values.astype(np.float32) / 255.0
        array[index] = values
    array.flush()
    del array
    return {
        "path": portable_path(destination),
        "shape": list(shape),
        "dtype": np.dtype(numpy_dtype).name,
        "layout": "NHWC",
        "sha256": sha256_file(destination),
        "size_bytes": destination.stat().st_size,
        "preprocessing": {
            "color_order": "RGB",
            "resize": [imgsz, imgsz],
            "scale": 1.0 / 255.0 if dtype == "float32" else "applied by runtime",
            "layout": "NHWC",
        },
    }


def build_calibration_set(
    *,
    name: str,
    selected: list[ImageRecord],
    all_records: list[ImageRecord],
    destination: Path,
    source_root: Path,
    method: str,
    seed: int,
    imgsz: int = 640,
    dtype: str = "uint8",
    write_tensor: bool = True,
) -> dict[str, Any]:
    destination = destination.resolve()
    images_dir = destination / "images"
    images_dir.mkdir(parents=True, exist_ok=True)
    for record in selected:
        shutil.copy2(record.path, images_dir / record.name)

    list_path = destination / "images.txt"
    list_path.write_text(
        "\n".join(portable_path(images_dir / record.name) for record in selected) + "\n",
        encoding="utf-8",
    )

    class_totals: Counter[int] = Counter()
    for record in selected:
        class_totals.update(record.class_counts)
    class_totals_payload = {
        CLASS_NAMES[class_id]: class_totals.get(class_id, 0) for class_id in range(len(CLASS_NAMES))
    }

    tensor_payload: dict[str, Any] | None = None
    if write_tensor:
        tensor_path = destination / f"{name}_nhwc.{ 'uint8' if dtype == 'uint8' else 'float32' }.npy"
        tensor_payload = write_nhwc_tensor(selected, tensor_path, imgsz=imgsz, dtype=dtype)

    manifest = {
        "name": name,
        "method": method,
        "seed": seed,
        "source_root": portable_path(source_root),
        "classes": list(CLASS_NAMES),
        "selection_size": len(selected),
        "dataset_size": len(all_records),
        "selection_sha256": hashlib.sha256(
            "\n".join(sorted(record.name for record in selected)).encode("utf-8")
        ).hexdigest(),
        "images": [record.to_dict() for record in selected],
        "class_totals": class_totals_payload,
        "statistics": {
            "brightness_mean": round(
                float(np.mean([record.brightness for record in selected])), 4
            ),
            "brightness_std": round(float(np.std([record.brightness for record in selected])), 4),
            "contrast_mean": round(float(np.mean([record.contrast for record in selected])), 4),
            "defect_boxes": int(sum(record.defect_count for record in selected)),
            "images_with_defects": int(sum(1 for record in selected if record.defect_count > 0)),
        },
        "image_list": list_path.name,
        "tensor": tensor_payload,
    }
    manifest_path = destination / "manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return manifest
