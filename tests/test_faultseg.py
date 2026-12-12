from __future__ import annotations

import json

from atlasq.datasets.faultseg import (
    CLASS_NAMES,
    build_detection_dataset,
    parse_label_line,
)


def test_parse_polygon_label_to_box():
    parsed = parse_label_line("0 0.1 0.1 0.3 0.1 0.3 0.3 0.1 0.3")
    assert parsed is not None
    class_id, cx, cy, width, height = parsed
    assert class_id == 0
    assert abs(cx - 0.2) < 1e-9
    assert abs(cy - 0.2) < 1e-9
    assert abs(width - 0.2) < 1e-9
    assert abs(height - 0.2) < 1e-9


def test_parse_box_label_is_preserved():
    parsed = parse_label_line("2 0.5 0.5 0.2 0.4")
    assert parsed is not None
    expected = (2, 0.5, 0.5, 0.2, 0.4)
    assert all(
        abs(actual - wanted) < 1e-9 for actual, wanted in zip(parsed, expected, strict=True)
    )


def test_parse_label_rejects_invalid_lines():
    assert parse_label_line("") is None
    assert parse_label_line("not a label") is None
    assert parse_label_line("9 0.1 0.1 0.2 0.2") is None
    assert parse_label_line("0 0.1 0.1 0.2 0.2 0.3") is None


def test_build_detection_dataset(tmp_path):
    source = tmp_path / "source"
    for split in ("train", "valid", "test"):
        (source / split / "images").mkdir(parents=True)
        (source / split / "labels").mkdir(parents=True)
    (source / "data.yaml").write_text("nc: 4\n", encoding="utf-8")
    (source / "train" / "images" / "a.jpg").write_bytes(b"image")
    (source / "train" / "labels" / "a.txt").write_text(
        "0 0.1 0.1 0.3 0.1 0.3 0.3 0.1 0.3\nbad line\n",
        encoding="utf-8",
    )

    destination = tmp_path / "destination"
    manifest = build_detection_dataset(source, destination)

    assert manifest["total_images"] == 1
    assert manifest["total_boxes"] == 1
    assert manifest["classes"] == list(CLASS_NAMES)
    label = (destination / "train" / "labels" / "a.txt").read_text(encoding="utf-8")
    assert label.split()[0] == "0"
    assert len(label.split()) == 5
    assert (destination / "train" / "images" / "a.jpg").exists()
    written = json.loads((destination / "manifest.json").read_text(encoding="utf-8"))
    assert written["splits"]["train"]["skipped_lines"] == 1
    assert written["splits"]["valid"]["images"] == 0
