"""Transfer splits that cannot leak.

A random partition of one survey measures the fit of a model to a camera and a
day. The splits here remove entire groups --- sites, sensors, or visibility
regimes --- so that a score on the test side is evidence about a structure or a
condition the model never saw. Every constructor returns index arrays and checks
the disjointness it promises, because a split that silently overlaps is worse
than no split at all.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Sequence, Tuple

import numpy as np


@dataclass(frozen=True)
class Record:
    """One observation, with the grouping keys a split is allowed to use."""

    record_id: str
    site: str
    sensor: str
    visibility: float


def _index_by_groups(records: Sequence[Record], key: str) -> Dict[str, List[int]]:
    groups: Dict[str, List[int]] = {}
    for i, r in enumerate(records):
        groups.setdefault(getattr(r, key), []).append(i)
    return groups


def group_holdout(
    records: Sequence[Record],
    key: str,
    fraction: float = 0.34,
    seed: int = 0,
) -> Tuple[np.ndarray, np.ndarray]:
    """Hold out whole groups of `key` ("site" or "sensor"), never single records.

    Returns (train_idx, test_idx). Raises when there are too few groups to hold
    any out, rather than quietly returning an empty test set.
    """
    if key not in ("site", "sensor"):
        raise ValueError("key must be site or sensor")
    groups = _index_by_groups(records, key)
    names = sorted(groups)
    if len(names) < 2:
        raise ValueError("need at least two distinct group values to hold one out")

    rng = np.random.default_rng(seed)
    order = rng.permutation(len(names))
    n_test = max(1, int(round(fraction * len(names))))
    n_test = min(n_test, len(names) - 1)
    test_groups = {names[i] for i in order[:n_test]}

    test_idx: List[int] = []
    train_idx: List[int] = []
    for name in names:
        target = test_idx if name in test_groups else train_idx
        target.extend(groups[name])

    train = np.array(sorted(train_idx), dtype=int)
    test = np.array(sorted(test_idx), dtype=int)
    _check_partition(train, test, len(records))

    held_out = {getattr(records[i], key) for i in test}
    kept = {getattr(records[i], key) for i in train}
    if held_out & kept:
        raise AssertionError("a group appears on both sides of the split")
    return train, test


def visibility_holdout(
    records: Sequence[Record], threshold: float,
) -> Tuple[np.ndarray, np.ndarray]:
    """Train on clear water, test on turbid: split by the covariate, not at random.

    visibility is a measured acquisition quantity (see Chapter 4), oriented so that
    larger means clearer. The test side is everything at or below the threshold.
    """
    values = np.array([r.visibility for r in records], dtype=float)
    train = np.flatnonzero(values > threshold)
    test = np.flatnonzero(values <= threshold)
    if train.size == 0 or test.size == 0:
        raise ValueError("threshold leaves one side of the split empty")
    _check_partition(train, test, len(records))
    return train, test


def _check_partition(train: np.ndarray, test: np.ndarray, n: int) -> None:
    if np.intersect1d(train, test).size:
        raise AssertionError("train and test indices overlap")
    if train.size + test.size != n:
        raise AssertionError("split does not cover every record exactly once")
