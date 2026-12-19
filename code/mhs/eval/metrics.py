"""Metrics that speak to the inspection decision rather than to pixel agreement.

Pixel intersection over union is reported because reviewers expect it, but the
numbers this thesis argues over are defect-level: whether a defect was found at all,
and at what cost in false alarms over intact surface.
"""

from __future__ import annotations

from typing import Sequence

import numpy as np


def _as_bool(mask) -> np.ndarray:
    return np.asarray(mask).astype(bool)


def iou(prediction, target) -> float:
    p, t = _as_bool(prediction), _as_bool(target)
    union = np.logical_or(p, t).sum()
    if union == 0:
        return 1.0
    return float(np.logical_and(p, t).sum() / union)


def dice(prediction, target) -> float:
    p, t = _as_bool(prediction), _as_bool(target)
    denom = p.sum() + t.sum()
    if denom == 0:
        return 1.0
    return float(2.0 * np.logical_and(p, t).sum() / denom)


def missed_defect_rate(
    predictions: Sequence[np.ndarray],
    targets: Sequence[np.ndarray],
    min_overlap: float = 0.1,
) -> float:
    """Share of true defects with no predicted region overlapping them enough.

    min_overlap is measured against the defect, not the prediction, so a method
    cannot pass by predicting a region far larger than the defect.
    """
    if len(predictions) != len(targets):
        raise ValueError("predictions and targets must be the same length")
    if len(predictions) == 0:
        raise ValueError("no defects to score")
    missed = 0
    for pred, target in zip(predictions, targets):
        p, t = _as_bool(pred), _as_bool(target)
        area = t.sum()
        if area == 0:
            raise ValueError("target mask is empty")
        if np.logical_and(p, t).sum() < min_overlap * area:
            missed += 1
    return missed / len(predictions)


def false_alarm_rate(
    predictions: Sequence[np.ndarray],
    targets: Sequence[np.ndarray],
) -> float:
    """Share of predicted-positive area that falls on intact surface."""
    if len(predictions) != len(targets):
        raise ValueError("predictions and targets must be the same length")
    predicted = sum(int(_as_bool(p).sum()) for p in predictions)
    if predicted == 0:
        return 0.0
    wrong = sum(
        int(np.logical_and(_as_bool(p), ~_as_bool(t)).sum())
        for p, t in zip(predictions, targets)
    )
    return wrong / predicted


def pareto_front(
    risk: Sequence[float], coverage: Sequence[float], effort: Sequence[float]
) -> np.ndarray:
    """Indices of the non-dominated (risk, coverage, effort) operating points.

    Lower risk and effort are better, higher coverage is better. Dropping the
    dominated points is what makes a three-way front readable as a trade-off
    rather than a scatter.
    """
    r = np.asarray(risk, dtype=float)
    c = np.asarray(coverage, dtype=float)
    e = np.asarray(effort, dtype=float)
    if not (r.shape == c.shape == e.shape):
        raise ValueError("risk, coverage and effort must have the same length")
    keep = []
    for i in range(r.size):
        dominated = np.any(
            (r <= r[i]) & (c >= c[i]) & (e <= e[i])
            & ((r < r[i]) | (c > c[i]) | (e < e[i]))
        )
        if not dominated:
            keep.append(i)
    return np.array(keep, dtype=int)
