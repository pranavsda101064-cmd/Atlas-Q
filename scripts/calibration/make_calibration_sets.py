from __future__ import annotations

import argparse
import json
from pathlib import Path

from atlasq.calibration.sets import (
    build_calibration_set,
    load_records,
    select_defect_heavy,
    select_domain_shift,
    select_random_stratified,
)
from atlasq.paths import portable_path


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Build FaultSeg calibration sets A/B/C.")
    parser.add_argument(
        "--data-root",
        type=Path,
        default=Path("data/faultseg/detection"),
    )
    parser.add_argument("--split", default="train")
    parser.add_argument("--output", type=Path, default=Path("artifacts/calibration"))
    parser.add_argument("--size", type=int, default=100)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--imgsz", type=int, default=640)
    parser.add_argument("--dtype", choices=["uint8", "float32"], default="uint8")
    parser.add_argument("--no-tensor", action="store_true")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    data_root = args.data_root.resolve()
    images_dir = data_root / args.split / "images"
    labels_dir = data_root / args.split / "labels"
    if not images_dir.exists():
        raise FileNotFoundError(images_dir)
    records = load_records(images_dir, labels_dir)
    if not records:
        raise SystemExit("no images found")
    size = min(args.size, len(records))
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=True)

    selections = {
        "calibration_a": (
            "deterministic random stratified by defect presence",
            select_random_stratified(records, size, args.seed),
        ),
        "calibration_b": (
            "defect-heavy weighted by Cracks, Discoloration, and Shelling boxes",
            select_defect_heavy(records, size, args.seed),
        ),
        "calibration_c": (
            "brightness/contrast stratified domain-shift sample",
            select_domain_shift(records, size, args.seed),
        ),
    }
    summaries = {}
    for name, (method, selected) in selections.items():
        manifest = build_calibration_set(
            name=name,
            selected=selected,
            all_records=records,
            destination=output / name,
            source_root=images_dir,
            method=method,
            seed=args.seed,
            imgsz=args.imgsz,
            dtype=args.dtype,
            write_tensor=not args.no_tensor,
        )
        summaries[name] = {
            "method": method,
            "images": manifest["selection_size"],
            "defect_boxes": manifest["statistics"]["defect_boxes"],
            "images_with_defects": manifest["statistics"]["images_with_defects"],
            "selection_sha256": manifest["selection_sha256"],
            "tensor_sha256": (manifest["tensor"] or {}).get("sha256"),
        }
    summary_path = output / "summary.json"
    summary_path.write_text(
        json.dumps(
            {
                "source": portable_path(images_dir),
                "dataset_size": len(records),
                "size": size,
                "seed": args.seed,
                "imgsz": args.imgsz,
                "dtype": args.dtype,
                "sets": summaries,
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    print(json.dumps(summaries, indent=2))


if __name__ == "__main__":
    main()
