"""Aggregation over sites, not over pixels.

A confidence interval computed over individual regions claims a precision the
data does not support: regions from one structure share a casting, a curing, a
fouling history, and a camera, so their errors are correlated. The unit of
independent replication in this thesis is the structure, and the cluster
bootstrap is the cheap way to say so without assuming a distribution.
"""

from __future__ import annotations

from typing import Callable, Dict, List, Sequence, Tuple

import numpy as np


def cluster_bootstrap(
    values: Sequence[float],
    clusters: Sequence[str],
    statistic: Callable[[np.ndarray], float] = np.mean,
    n_resamples: int = 2000,
    confidence: float = 0.95,
    seed: int = 0,
) -> Tuple[float, float, float]:
    """Percentile interval for a statistic, resampling whole clusters.

    Returns (point, low, high). With fewer than three clusters the interval is
    returned as nan rather than fabricated, because two clusters cannot describe a
    distribution.
    """
    v = np.asarray(values, dtype=float)
    c = np.asarray(clusters)
    if v.shape != c.shape:
        raise ValueError("values and clusters must have the same length")

    point = float(statistic(v))
    by_cluster: Dict[str, List[int]] = {}
    for i, name in enumerate(c):
        by_cluster.setdefault(str(name), []).append(i)
    names = sorted(by_cluster)
    if len(names) < 3:
        return point, float("nan"), float("nan")

    rng = np.random.default_rng(seed)
    draws = np.empty(n_resamples, dtype=float)
    for b in range(n_resamples):
        chosen = rng.integers(0, len(names), size=len(names))
        idx: List[int] = []
        for k in chosen:
            idx.extend(by_cluster[names[k]])
        draws[b] = statistic(v[np.array(idx, dtype=int)])

    alpha = (1.0 - confidence) / 2.0
    low, high = np.quantile(draws, [alpha, 1.0 - alpha])
    return point, float(low), float(high)
