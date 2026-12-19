"""Calibration metrics quoted in the thesis tables."""

from __future__ import annotations

from typing import Sequence, Tuple

import numpy as np


def reliability_curve(
    probabilities: Sequence[float], labels: Sequence[bool], bins: int = 15
) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Per-bin mean predicted probability, empirical frequency and count."""
    p = np.asarray(probabilities, dtype=float)
    y = np.asarray(labels, dtype=float)
    edges = np.linspace(0.0, 1.0, bins + 1)
    idx = np.clip(np.digitize(p, edges[1:-1], right=True), 0, bins - 1)

    mean_p = np.full(bins, np.nan)
    freq = np.full(bins, np.nan)
    counts = np.zeros(bins, dtype=int)
    for b in range(bins):
        mask = idx == b
        counts[b] = int(mask.sum())
        if counts[b]:
            mean_p[b] = float(p[mask].mean())
            freq[b] = float(y[mask].mean())
    return mean_p, freq, counts


def expected_calibration_error(
    probabilities: Sequence[float], labels: Sequence[bool], bins: int = 15
) -> float:
    """Count-weighted gap between predicted probability and observed frequency."""
    mean_p, freq, counts = reliability_curve(probabilities, labels, bins=bins)
    total = counts.sum()
    if total == 0:
        return float("nan")
    gap = np.abs(np.nan_to_num(mean_p) - np.nan_to_num(freq))
    return float(np.sum(gap * counts) / total)


def brier_score(probabilities: Sequence[float], labels: Sequence[bool]) -> float:
    p = np.asarray(probabilities, dtype=float)
    y = np.asarray(labels, dtype=float)
    return float(np.mean((p - y) ** 2))
