"""Detecting the regime in which a certificate is void.

Chapter 6 makes a claim that has to be earned rather than asserted: the failure that
weighting cannot repair is invisible from labelled data but visible from unlabelled
data. Two statistics do that work.

The first is a shift in the acquisition covariates, which says that weighting is
needed and sound. The second is a shift in the score distribution *within* covariate
bins, which says the score--label mechanism has moved and no reweighting can help. The
distinction matters because the remedies are opposite: the first calls for weights, the
second calls for withdrawing the guarantee.

Both are two-sample tests on unlabelled data, so the analysis is a kernel two-sample
test with a permutation null. The within-bin test is Bonferroni-corrected over bins,
and a bin with too few deployment samples is not tested at all -- an untested bin is
reported as untested rather than quietly passed.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Sequence, Tuple

import numpy as np


def _sq_dists(x: np.ndarray, y: np.ndarray) -> np.ndarray:
    return (
        np.sum(x ** 2, axis=1)[:, None]
        + np.sum(y ** 2, axis=1)[None, :]
        - 2.0 * x @ y.T
    )


def _median_bandwidth(x: np.ndarray, y: np.ndarray) -> float:
    pooled = np.vstack([x, y])
    if pooled.shape[0] < 2:
        return 1.0
    d = np.sqrt(np.maximum(_sq_dists(pooled[:50], pooled[:50]), 0.0))
    off = d[np.triu_indices_from(d, k=1)]
    med = float(np.median(off)) if off.size else 1.0
    return med if med > 0.0 else 1.0


def mmd_squared(
    x: np.ndarray, y: np.ndarray, bandwidth: Optional[float] = None
) -> Tuple[float, float]:
    """Unbiased squared MMD with an RBF kernel, and the bandwidth used."""
    a = np.asarray(x, dtype=float).reshape(len(x), -1)
    b = np.asarray(y, dtype=float).reshape(len(y), -1)
    h = bandwidth if bandwidth is not None else _median_bandwidth(a, b)
    gamma = 1.0 / (2.0 * h * h)

    k_aa = np.exp(-gamma * np.maximum(_sq_dists(a, a), 0.0))
    k_bb = np.exp(-gamma * np.maximum(_sq_dists(b, b), 0.0))
    k_ab = np.exp(-gamma * np.maximum(_sq_dists(a, b), 0.0))

    na, nb = a.shape[0], b.shape[0]
    if na < 2 or nb < 2:
        return 0.0, h

    term_aa = (k_aa.sum() - np.trace(k_aa)) / (na * (na - 1))
    term_bb = (k_bb.sum() - np.trace(k_bb)) / (nb * (nb - 1))
    return float(term_aa + term_bb - 2.0 * k_ab.mean()), float(h)


def permutation_test(
    x: np.ndarray,
    y: np.ndarray,
    n_permutations: int = 200,
    seed: int = 0,
    max_n: int = 400,
) -> Dict[str, float]:
    """Permutation p-value for the two-sample MMD statistic.

    Groups are subsampled to max_n before the test, and the kernel is evaluated once on
    the pooled sample so that each permutation is index arithmetic rather than a fresh
    kernel. Without both, a four-thousand-sample bin takes minutes per test and the
    detector is unusable on a survey; with them it takes milliseconds and answers the
    same question.
    """
    a = np.asarray(x, dtype=float).reshape(len(x), -1)
    b = np.asarray(y, dtype=float).reshape(len(y), -1)
    rng = np.random.default_rng(seed)
    if a.shape[0] > max_n:
        a = a[rng.choice(a.shape[0], max_n, replace=False)]
    if b.shape[0] > max_n:
        b = b[rng.choice(b.shape[0], max_n, replace=False)]

    pooled = np.vstack([a, b])
    h = _median_bandwidth(a, b)
    gamma = 1.0 / (2.0 * h * h)
    k = np.exp(-gamma * np.maximum(_sq_dists(pooled, pooled), 0.0))
    na = a.shape[0]
    n_total = pooled.shape[0]

    def statistic(idx_a: np.ndarray, idx_b: np.ndarray) -> float:
        na_, nb_ = idx_a.size, idx_b.size
        if na_ < 2 or nb_ < 2:
            return 0.0
        kaa = k[np.ix_(idx_a, idx_a)]
        kbb = k[np.ix_(idx_b, idx_b)]
        term_aa = (kaa.sum() - np.trace(kaa)) / (na_ * (na_ - 1))
        term_bb = (kbb.sum() - np.trace(kbb)) / (nb_ * (nb_ - 1))
        term_ab = k[np.ix_(idx_a, idx_b)].sum() / (na_ * nb_)
        return float(term_aa + term_bb - 2.0 * term_ab)

    base = np.arange(n_total)
    observed = statistic(base[:na], base[na:])
    count = 0
    for _ in range(n_permutations):
        perm = rng.permutation(n_total)
        if statistic(perm[:na], perm[na:]) >= observed:
            count += 1

    return {
        "statistic": float(observed),
        "p_value": float((count + 1) / (n_permutations + 1)),
        "bandwidth": float(h),
    }


@dataclass
class ShiftReport:
    """Outcome of the two-tier shift analysis."""

    covariate: Dict[str, float]
    within_bin: List[Dict[str, object]] = field(default_factory=list)
    alpha: float = 0.05
    min_bin: int = 100

    @property
    def covariate_shift(self) -> bool:
        return self.covariate["p_value"] < self.alpha

    @property
    def mechanism_shift(self) -> bool:
        """True when any tested bin shows a score shift beyond the covariate one."""
        tested = [b for b in self.within_bin if b["tested"]]
        if not tested:
            return False
        threshold = self.alpha / len(tested)
        return any(float(b["p_value"]) < threshold for b in tested)

    def summary(self) -> str:
        lines = [
            f"covariate shift: {self.covariate_shift} "
            f"(p={self.covariate['p_value']:.4f}, MMD^2={self.covariate['statistic']:.4f})",
            f"mechanism shift: {self.mechanism_shift}",
        ]
        for b in self.within_bin:
            if b["tested"]:
                lines.append(
                    f"  bin {b['bin']}: n={b['n_cal']}/{b['n_dep']} "
                    f"p={b['p_value']:.4f}"
                )
            else:
                lines.append(f"  bin {b['bin']}: untested (too few deployment samples)")
        return "\n".join(lines)


def shift_report(
    calibration_covariate: Sequence[float],
    deployment_covariate: Sequence[float],
    calibration_score: Sequence[float],
    deployment_score: Sequence[float],
    bins: int = 4,
    alpha: float = 0.05,
    min_bin: int = 100,
    n_permutations: int = 200,
    seed: int = 0,
) -> ShiftReport:
    """Run the covariate test, then the within-bin score test.

    Bins are quantiles of the calibration covariate. Within each bin the deployment
    scores are compared with the calibration scores that fall in the same bin, so that
    a score shift caused only by the covariate cannot masquerade as a mechanism change.
    """
    cal_cov = np.asarray(calibration_covariate, dtype=float)
    dep_cov = np.asarray(deployment_covariate, dtype=float)
    cal_score = np.asarray(calibration_score, dtype=float)
    dep_score = np.asarray(deployment_score, dtype=float)
    if not (cal_cov.shape == cal_score.shape and dep_cov.shape == dep_score.shape):
        raise ValueError("covariate and score arrays must agree in length")

    report = ShiftReport(
        covariate=permutation_test(
            cal_cov[:, None], dep_cov[:, None], n_permutations=n_permutations, seed=seed
        ),
        alpha=alpha,
        min_bin=min_bin,
    )

    edges = np.quantile(cal_cov, np.linspace(0.0, 1.0, bins + 1))
    edges = np.unique(edges)
    for i in range(len(edges) - 1):
        lo, hi = edges[i], edges[i + 1]
        last = i == len(edges) - 2
        cal_mask = (cal_cov >= lo) & ((cal_cov <= hi) if last else (cal_cov < hi))
        dep_mask = (dep_cov >= lo) & ((dep_cov <= hi) if last else (dep_cov < hi))
        n_cal, n_dep = int(cal_mask.sum()), int(dep_mask.sum())
        entry: Dict[str, object] = {
            "bin": i,
            "range": (float(lo), float(hi)),
            "n_cal": n_cal,
            "n_dep": n_dep,
            "tested": n_cal >= min_bin and n_dep >= min_bin,
            "p_value": float("nan"),
            "statistic": float("nan"),
        }
        if entry["tested"]:
            result = permutation_test(
                cal_score[cal_mask][:, None],
                dep_score[dep_mask][:, None],
                n_permutations=n_permutations,
                seed=seed + 1 + i,
            )
            entry["p_value"] = result["p_value"]
            entry["statistic"] = result["statistic"]
        report.within_bin.append(entry)

    return report

def residualise(
    calibration_covariate: np.ndarray,
    deployment_covariate: np.ndarray,
    calibration_score: np.ndarray,
    deployment_score: np.ndarray,
    degree: int = 3,
) -> Tuple[np.ndarray, np.ndarray]:
    """Remove the covariate's own effect on the score before comparing distributions.

    Hard bins trade false alarms against power: wide bins leave a residual covariate
    effect inside each bin, narrow bins leave too few samples. Fitting a smooth curve
    through the calibration scores and comparing residuals avoids the trade-off
    altogether, because the covariate effect is removed continuously rather than
    approximated piecewise.
    """
    x_cal = np.asarray(calibration_covariate, dtype=float)
    x_dep = np.asarray(deployment_covariate, dtype=float)
    y_cal = np.asarray(calibration_score, dtype=float)
    y_dep = np.asarray(deployment_score, dtype=float)

    def basis(x: np.ndarray) -> np.ndarray:
        return np.vstack([x ** k for k in range(degree + 1)]).T

    design = basis(x_cal)
    coef, *_ = np.linalg.lstsq(design, y_cal, rcond=None)
    return y_cal - design @ coef, y_dep - basis(x_dep) @ coef


def residual_shift_report(
    calibration_covariate: Sequence[float],
    deployment_covariate: Sequence[float],
    calibration_score: Sequence[float],
    deployment_score: Sequence[float],
    alpha: float = 0.05,
    degree: int = 3,
    n_permutations: int = 200,
    seed: int = 0,
) -> Dict[str, object]:
    """Test for a mechanism change with the covariate effect residualised away.

    Returns the covariate test, the residual test, and a flag for each. This is the
    test used for the guarantee gate; the binned version is kept because it is the one
    a reader can check by hand, and because agreement between a piecewise and a
    continuous treatment is itself evidence that neither is an artefact.
    """
    covariate = permutation_test(
        np.asarray(calibration_covariate, dtype=float)[:, None],
        np.asarray(deployment_covariate, dtype=float)[:, None],
        n_permutations=n_permutations,
        seed=seed,
    )
    res_cal, res_dep = residualise(
        np.asarray(calibration_covariate, dtype=float),
        np.asarray(deployment_covariate, dtype=float),
        np.asarray(calibration_score, dtype=float),
        np.asarray(deployment_score, dtype=float),
        degree=degree,
    )
    residual = permutation_test(
        res_cal[:, None], res_dep[:, None], n_permutations=n_permutations, seed=seed + 1
    )
    return {
        "covariate": covariate,
        "residual": residual,
        "covariate_shift": bool(covariate["p_value"] < alpha),
        "mechanism_shift": bool(residual["p_value"] < alpha),
    }
