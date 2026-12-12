from __future__ import annotations

import json
from pathlib import Path

import numpy as np
from PIL import Image

from atlasq.calibration.sets import (
    ImageRecord,
    build_calibration_set,
    read_class_counts,
    select_defect_heavy,
    select_domain_shift,
    select_random_stratified,
    write_nhwc_tensor,
)


def make_records(tmp_path: Path, count: int = 6) -> list[ImageRecord]:
    records = []
    for index in range(count):
        image_path = tmp_path / f"{index}.jpg"
        image = Image.new("RGB", (32, 32), color=(index * 30, 100, 150))
        image.save(image_path)
        records.append(
            ImageRecord(
                path=image_path,
                name=image_path.name,
                sha256=f"{index:064d}",
                class_counts={0: index % 3, 2: 1, 3: 1},
                brightness=float(index * 10),
                contrast=float(index),
            )
        )
    return records


def test_read_class_counts(tmp_path):
    label = tmp_path / "a.txt"
    label.write_text("0 0.1 0.1 0.2 0.2\n2 0.1 0.1 0.2 0.2\nbad\n", encoding="utf-8")
    assert read_class_counts(label) == {0: 1, 2: 1}


def test_selection_is_deterministic(tmp_path):
    records = make_records(tmp_path)
    first = select_random_stratified(records, 4, seed=7)
    second = select_random_stratified(records, 4, seed=7)
    assert [record.name for record in first] == [record.name for record in second]
    assert len(first) == 4


def test_defect_heavy_and_domain_shift(tmp_path):
    records = make_records(tmp_path)
    heavy = select_defect_heavy(records, 3, seed=7)
    assert len(heavy) == 3
    assert heavy[0].class_counts[0] >= heavy[-1].class_counts[0]
    shifted = select_domain_shift(records, 4, seed=7)
    assert len(shifted) == 4


def test_write_nhwc_tensor(tmp_path):
    records = make_records(tmp_path, count=2)
    destination = tmp_path / "cal.npy"
    payload = write_nhwc_tensor(records, destination, imgsz=32)
    array = np.load(destination)
    assert array.shape == (2, 32, 32, 3)
    assert array.dtype == np.uint8
    assert payload["layout"] == "NHWC"
    assert payload["sha256"]


def test_build_calibration_set(tmp_path):
    records = make_records(tmp_path)
    destination = tmp_path / "calibration_a"
    manifest = build_calibration_set(
        name="calibration_a",
        selected=records[:3],
        all_records=records,
        destination=destination,
        source_root=tmp_path,
        method="test",
        seed=7,
        imgsz=32,
        write_tensor=True,
    )
    assert manifest["selection_size"] == 3
    assert (destination / "images.txt").exists()
    assert (destination / "manifest.json").exists()
    written = json.loads((destination / "manifest.json").read_text(encoding="utf-8"))
    assert written["tensor"]["shape"] == [3, 32, 32, 3]


def test_calibration_manifest_is_deterministic(tmp_path):
    records = make_records(tmp_path)
    destination = tmp_path / "calibration_a"
    kwargs = {
        "name": "calibration_a",
        "selected": records[:3],
        "all_records": records,
        "destination": destination,
        "source_root": tmp_path,
        "method": "test",
        "seed": 7,
        "imgsz": 32,
        "write_tensor": True,
    }
    build_calibration_set(**kwargs)
    first = (destination / "manifest.json").read_text(encoding="utf-8")
    build_calibration_set(**kwargs)
    second = (destination / "manifest.json").read_text(encoding="utf-8")
    assert first == second
