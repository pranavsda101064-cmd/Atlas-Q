"""Evaluation helpers for ultralytics detection metrics."""

from __future__ import annotations

from typing import Any


def _to_list(value: Any) -> list[float]:
    if value is None:
        return []
    if hasattr(value, "tolist"):
        return [float(item) for item in value.tolist()]
    return [float(item) for item in value]


def summarize_detection_metrics(metrics: Any, class_names: list[str] | tuple[str, ...]) -> dict[str, Any]:
    """Map per-class arrays onto the full class list, including absent classes."""
    box = metrics.box
    class_index = _to_list(getattr(box, "ap_class_index", []))
    precision = _to_list(getattr(box, "p", []))
    recall = _to_list(getattr(box, "r", []))
    ap50 = _to_list(getattr(box, "ap50", []))
    ap50_95 = _to_list(getattr(box, "ap", []))

    per_class: dict[str, dict[str, float | None]] = {
        name: {"precision": None, "recall": None, "ap50": None, "ap50_95": None}
        for name in class_names
    }
    present: list[str] = []
    for position, class_id in enumerate(class_index):
        index = int(class_id)
        if index < 0 or index >= len(class_names):
            continue
        name = class_names[index]
        present.append(name)
        per_class[name] = {
            "precision": precision[position] if position < len(precision) else None,
            "recall": recall[position] if position < len(recall) else None,
            "ap50": ap50[position] if position < len(ap50) else None,
            "ap50_95": ap50_95[position] if position < len(ap50_95) else None,
        }

    return {
        "results_dict": {key: float(value) for key, value in metrics.results_dict.items()},
        "per_class": per_class,
        "present_classes": present,
        "speed_ms": metrics.speed,
        "confusion_matrix": metrics.confusion_matrix.matrix.tolist(),
        "fitness": float(metrics.fitness),
    }
