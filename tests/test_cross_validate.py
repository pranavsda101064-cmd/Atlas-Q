from __future__ import annotations

import importlib.util
import json
import random
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "training" / "cross_validate.py"


@pytest.fixture(scope="module")
def cv():
    spec = importlib.util.spec_from_file_location("atlasq_cross_validate", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_frame_key_collapses_augmentation_variants(cv) -> None:
    """Roboflow appends a hash per augmented copy; the source frame is the prefix."""
    variants = [
        "frame5984_jpg.rf.9e98985652606dac3fc706314459d2e9",
        "frame5984_jpg.rf.cb480c590cef75720d5b5b96dfb5e1b7",
        "frame5984_jpg.rf.cc621677a96e8f5b403e796e882e64cb",
    ]
    keys = {cv.frame_key(stem) for stem in variants}
    assert keys == {"frame5984"}


def test_frame_key_separates_distinct_frames(cv) -> None:
    assert cv.frame_key("frame5984_jpg.rf.abc") != cv.frame_key("frame5985_jpg.rf.abc")


def test_frame_key_handles_plain_names(cv) -> None:
    assert cv.frame_key("image_0001") == "image_0001"


def test_frame_key_handles_png_export(cv) -> None:
    assert cv.frame_key("frame0007_png.rf.abc123") == "frame0007"


def test_folds_partition_without_overlap() -> None:
    """Every image appears in exactly one held-out fold."""
    names = [f"img_{index}" for index in range(23)]
    rng = random.Random(42)
    shuffled = list(names)
    rng.shuffle(shuffled)
    folds = [shuffled[i::5] for i in range(5)]

    flattened = [name for fold in folds for name in fold]
    assert sorted(flattened) == sorted(names), "folds must cover every image exactly once"
    assert len(set(flattened)) == len(flattened), "an image was held out twice"
    assert max(len(fold) for fold in folds) - min(len(fold) for fold in folds) <= 1


def test_mean_std_reports_sample_deviation(cv) -> None:
    result = cv.mean_std([0.6, 0.7, 0.8])
    assert result is not None
    assert result["mean"] == pytest.approx(0.7)
    assert result["std"] == pytest.approx(0.1)
    assert result["n"] == 3


def test_mean_std_single_value_has_no_spread(cv) -> None:
    assert cv.mean_std([0.5]) == {"mean": 0.5, "std": 0.0, "n": 1}


def test_mean_std_ignores_nothing_when_empty(cv) -> None:
    assert cv.mean_std([]) is None


def test_pythonpath_reaches_script_imports(cv) -> None:
    """The script imports package modules, so it must not rely on cwd."""
    assert cv.CLASS_NAMES == ("Cracks-Scratches", "Discoloration", "Shelling", "Wheel")


def _write_report(directory: Path, *, group: str, leaked: int, name: str) -> Path:
    payload = {
        "created_at": "2026-12-12T00:00:00+00:00",
        "provenance": "measured_desktop",
        "group": group,
        "folds": 5,
        "seed": 42,
        "imgsz": 640,
        "batch": 16,
        "evaluated_split": "train",
        "weights_sha256": None,
        "aggregates": {"map50": {"mean": 0.95, "std": 0.02, "n": 5}},
        "per_class_aggregates": {"Wheel": {"ap50_95": {"mean": 0.98, "std": 0.0, "n": 5}}},
        "leakage": {"frames_also_in_train_total": leaked, "val_frames_total": 803},
        "fold_records": [],
    }
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / f"faultseg_yolov8n_crossval{name}.json"
    path.write_text(json.dumps(payload), encoding="utf-8")
    return path


def test_index_cross_validation_leads_with_frame_disjoint(tmp_path: Path) -> None:
    """The defensible number must sort first so it is what the UI headlines."""
    from atlasq.training import index_cross_validation

    _write_report(tmp_path, group="image", leaked=397, name="")
    _write_report(tmp_path, group="frame", leaked=0, name="_frames")

    reports = index_cross_validation(tmp_path)
    assert [report["group"] for report in reports] == ["frame", "image"]
    assert reports[0]["leakage"]["frames_also_in_train_total"] == 0


def test_index_cross_validation_skips_unreadable_and_empty(tmp_path: Path) -> None:
    from atlasq.training import index_cross_validation

    assert index_cross_validation(tmp_path) == []
    (tmp_path / "faultseg_yolov8n_crossval_bad.json").write_text("{not json", encoding="utf-8")
    (tmp_path / "faultseg_yolov8n_crossval_empty.json").write_text("{}", encoding="utf-8")
    assert index_cross_validation(tmp_path) == []
