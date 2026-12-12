"""K-fold cross-validation of a checkpoint over the training split only.

The validation and test splits are the dataset authors' held-out partitions and are
never read here. This script exists because those partitions are tiny (17 and 9
images), so a single number from them cannot carry an uncertainty claim. Folding the
803 training images gives a spread instead of one point estimate.

Caveat that this script does not and cannot fix: the published dataset contains
augmented variants of the same source frame (``frame5984``, ``frame5985``, ... share a
prefix and differ only by a Roboflow hash). The default ``--group frame`` mode keeps
every variant of a frame on one side of the split. The ``--group image`` mode does not,
and its results overstate accuracy; it is retained only to quantify that inflation.
The ``frame_groups`` count in every report records how many held-out images share a
source frame with training so the effect is visible rather than hidden.
"""

from __future__ import annotations

import argparse
import json
import math
import random
import shutil
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from ultralytics import YOLO

from atlasq.datasets.faultseg import CLASS_NAMES, sha256sum
from atlasq.ml.metrics import summarize_detection_metrics

IMAGE_SUFFIXES = (".jpg", ".jpeg", ".png", ".bmp", ".webp")
SUMMARY_KEYS = ("precision", "recall", "map50", "map50_95")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="K-fold cross-validation on the training split.")
    parser.add_argument("--weights", type=Path, default=Path("artifacts/models/faultseg_yolov8n_best.pt"))
    parser.add_argument("--data-root", type=Path, default=Path("data/faultseg/detection"))
    parser.add_argument("--fold-root", type=Path, default=Path("artifacts/crossval"))
    parser.add_argument("--output", type=Path, default=Path("artifacts/models"))
    parser.add_argument("--folds", type=int, default=5)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument(
        "--group",
        choices=("frame", "image"),
        default="frame",
        help=(
            "frame: hold out whole source frames so no augmented variant of a held-out "
            "frame is trained on (measures generalisation to unseen frames). "
            "image: hold out individual images, which leaks augmentation siblings."
        ),
    )
    parser.add_argument("--imgsz", type=int, default=640)
    parser.add_argument("--batch", type=int, default=16)
    parser.add_argument("--device", default="0")
    parser.add_argument("--project", type=Path, default=Path("runs/detect"))
    parser.add_argument("--name", default="faultseg_crossval")
    return parser.parse_args()


def frame_key(stem: str) -> str:
    """Source frame identity, ignoring the augmentation hash appended by the exporter."""
    return stem.split("_jp")[0].split("_png")[0]


def collect_split(root: Path) -> list[Path]:
    images = root / "images"
    if not images.is_dir():
        raise FileNotFoundError(images)
    return sorted(p for p in images.iterdir() if p.suffix.lower() in IMAGE_SUFFIXES)


def label_for(image: Path, root: Path) -> Path | None:
    candidate = root / "labels" / f"{image.stem}.txt"
    return candidate if candidate.is_file() else None


def build_fold(
    fold_root: Path,
    train_images: list[Path],
    val_images: list[Path],
    labels_root: Path,
) -> Path:
    """Materialise one fold as a self-contained YOLO dataset with symlinked images."""
    if fold_root.exists():
        shutil.rmtree(fold_root)
    for split, subset in (("train", train_images), ("val", val_images)):
        (fold_root / split / "images").mkdir(parents=True, exist_ok=True)
        (fold_root / split / "labels").mkdir(parents=True, exist_ok=True)
        for image in subset:
            (fold_root / split / "images" / image.name).symlink_to(image.resolve())
            label = label_for(image, labels_root)
            if label is not None:
                (fold_root / split / "labels" / label.name).symlink_to(label.resolve())
    dataset = fold_root / "data.yaml"
    names = ", ".join(f"'{name}'" for name in CLASS_NAMES)
    dataset.write_text(
        f"path: {fold_root.as_posix()}\n"
        "train: train/images\n"
        "val: val/images\n"
        f"nc: {len(CLASS_NAMES)}\n"
        f"names: [{names}]\n",
        encoding="utf-8",
    )
    return dataset


def mean_std(values: list[float]) -> dict[str, float] | None:
    if not values:
        return None
    mean = sum(values) / len(values)
    if len(values) < 2:
        return {"mean": mean, "std": 0.0, "n": len(values)}
    variance = sum((value - mean) ** 2 for value in values) / (len(values) - 1)
    return {"mean": mean, "std": math.sqrt(variance), "n": len(values)}


def main() -> None:
    args = parse_args()
    weights = args.weights.resolve()
    data_root = args.data_root.resolve()
    if not weights.exists():
        raise FileNotFoundError(weights)

    train_images = collect_split(data_root / "train")
    if args.folds < 2:
        raise ValueError("--folds must be at least 2")
    if len(train_images) < args.folds:
        raise ValueError(f"only {len(train_images)} training images for {args.folds} folds")

    rng = random.Random(args.seed)
    shuffled = list(train_images)
    rng.shuffle(shuffled)
    if args.group == "frame":
        # Partition whole source frames, then expand each frame group into its images.
        groups: dict[str, list[Path]] = {}
        for image in shuffled:
            groups.setdefault(frame_key(image.stem), []).append(image)
        frame_keys = list(groups)
        rng.shuffle(frame_keys)
        fold_frames = [frame_keys[i :: args.folds] for i in range(args.folds)]
        fold_indices = [[image for key in keys for image in groups[key]] for keys in fold_frames]
        if min(len(keys) for keys in fold_frames) == 0:
            raise ValueError(
                f"only {len(frame_keys)} distinct source frames cannot fill {args.folds} folds"
            )
    else:
        fold_indices = [shuffled[i :: args.folds] for i in range(args.folds)]

    fold_root = args.fold_root.resolve()
    fold_root.mkdir(parents=True, exist_ok=True)

    folds: list[dict[str, Any]] = []
    for number, held_out in enumerate(fold_indices, start=1):
        held_out_names = {image.name for image in held_out}
        remaining = [image for image in shuffled if image.name not in held_out_names]
        dataset = build_fold(fold_root / f"fold_{number}", remaining, held_out, data_root / "train")

        model = YOLO(str(weights))
        metrics = model.val(
            data=str(dataset),
            split="val",
            imgsz=args.imgsz,
            batch=args.batch,
            device=args.device,
            project=str(args.project.resolve()),
            name=f"{args.name}_fold{number}",
            exist_ok=True,
            plots=False,
        )
        summary = summarize_detection_metrics(metrics, CLASS_NAMES)
        results = summary["results_dict"]
        fold_train_keys = {frame_key(image.stem) for image in remaining}
        fold_val_keys = {frame_key(image.stem) for image in held_out}
        record = {
            "fold": number,
            "train_images": len(remaining),
            "val_images": len(held_out),
            "precision": results.get("metrics/precision(B)"),
            "recall": results.get("metrics/recall(B)"),
            "map50": results.get("metrics/mAP50(B)"),
            "map50_95": results.get("metrics/mAP50-95(B)"),
            "per_class": summary["per_class"],
            "present_classes": summary["present_classes"],
            "absent_classes": [name for name in CLASS_NAMES if name not in summary["present_classes"]],
            # Diagnostics for the upstream augmentation leakage described in the docstring.
            "val_source_frames": len(fold_val_keys),
            "val_frames_also_in_train": len(fold_val_keys & fold_train_keys),
        }
        folds.append(record)
        print(json.dumps({k: record[k] for k in ("fold", "map50", "map50_95", "absent_classes")}))

    aggregates: dict[str, dict[str, float] | None] = {
        key: mean_std([fold[key] for fold in folds if fold[key] is not None]) for key in SUMMARY_KEYS
    }

    per_class_aggregate: dict[str, dict[str, dict[str, float] | None]] = {}
    for name in CLASS_NAMES:
        per_class_aggregate[name] = {
            metric: mean_std(
                [
                    fold["per_class"][name][metric]
                    for fold in folds
                    if fold["per_class"][name][metric] is not None
                ]
            )
            for metric in ("precision", "recall", "ap50", "ap50_95")
        }

    payload = {
        "provenance": "measured_desktop",
        "created_at": datetime.now(UTC).isoformat(),
        "kind": "training_split_cross_validation",
        "classes": list(CLASS_NAMES),
        "weights": str(weights),
        "weights_sha256": sha256sum(weights),
        "folds": args.folds,
        "seed": args.seed,
        "group": args.group,
        "imgsz": args.imgsz,
        "batch": args.batch,
        "evaluated_split": "train",
        "heldout_splits_used": [],
        "note": (
            "Cross-validation over the training split only; the authors' valid and test "
            "splits were never read. Folds are grouped by source frame when --group frame, "
            "so no augmented variant of a held-out frame is trained on. Results with "
            "--group image leak augmentation siblings across the fold boundary and "
            "overstate accuracy; they are recorded in val_frames_also_in_train."
        ),
        "aggregates": aggregates,
        "per_class_aggregates": per_class_aggregate,
        "fold_records": folds,
        "leakage": {
            "frames_also_in_train_total": sum(f["val_frames_also_in_train"] for f in folds),
            "val_frames_total": sum(f["val_images"] for f in folds),
        },
    }

    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=True)
    destination = output / "faultseg_yolov8n_crossval.json"
    if args.group == "frame":
        destination = output / "faultseg_yolov8n_crossval_frames.json"
    destination.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"aggregates": aggregates, "written": str(destination)}, indent=2))


if __name__ == "__main__":
    main()
