"""Latency and throughput statistics."""

from __future__ import annotations

from collections.abc import Sequence

import numpy as np


def summarize_latency(samples_ms: Sequence[float]) -> dict[str, float | int | None]:
    """Return count, percentiles, and dispersion for latency samples in milliseconds.

    An empty sample list is a valid "not measured" result and returns null stats.
    Values must be finite and non-negative.
    """
    if not samples_ms:
        return {
            "count": 0,
            "min_ms": None,
            "max_ms": None,
            "mean_ms": None,
            "std_ms": None,
            "p50_ms": None,
            "p95_ms": None,
            "p99_ms": None,
        }

    samples = np.asarray(list(samples_ms), dtype=np.float64)
    if samples.ndim != 1:
        raise ValueError("latency samples must be one-dimensional")
    if not np.all(np.isfinite(samples)):
        raise ValueError("latency samples must be finite")
    if np.any(samples < 0):
        raise ValueError("latency samples must be non-negative")

    return {
        "count": int(samples.size),
        "min_ms": float(samples.min()),
        "max_ms": float(samples.max()),
        "mean_ms": float(samples.mean()),
        "std_ms": float(samples.std(ddof=1)) if samples.size > 1 else 0.0,
        "p50_ms": float(np.percentile(samples, 50)),
        "p95_ms": float(np.percentile(samples, 95)),
        "p99_ms": float(np.percentile(samples, 99)),
    }


def throughput_from_latency(p50_ms: float | None, batch_size: int = 1) -> float | None:
    """Inferences per second implied by the median per-batch latency."""
    if p50_ms is None or p50_ms <= 0 or batch_size <= 0:
        return None
    return (1000.0 / p50_ms) * batch_size
