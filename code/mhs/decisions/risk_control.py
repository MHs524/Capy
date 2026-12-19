"""Three-way, risk-controlled inspection decisions.

A detector that reports only *damage* or *no damage* fails silently: a cleared
region may be intact, or it may simply have been seen too poorly. This module
turns a damage score into one of three actions -- clear, flag, or defer -- with a
bound on the one error that matters operationally: the missed-damage rate among
the regions the system clears.

What is guaranteed where
------------------------
calibrate_clear_threshold bounds the missed-damage rate with Clopper-Pearson
intervals evaluated simultaneously over a grid of candidate thresholds, each at
level delta/m for m candidates. The union bound makes the certificate hold for
the threshold actually chosen, with probability at least 1 - delta, in finite
samples:

    P(damage | cleared) <= alpha

valid when the calibration and deployment samples are exchangeable. The price of
simultaneity is conservatism: with a thousand calibration regions a clear
threshold at five percent tolerates roughly one observed miss per thirty cleared
regions, not one per twenty. That is a property of the problem, not of the
implementation, and it is why the thesis reports the calibration-set size needed
for each operating point rather than assuming it.

calibrate_clear_threshold_weighted is the case that matters at sea, where they
are not: turbidity, range and gain shift between surveys. It reweights the
calibration sample by an estimated density ratio and bounds the effective counts.
That is a weighted-conformal approximation (Barber et al. 2023), not a
certificate: the error in the estimated weights is covered by no bound. The
thesis therefore validates it empirically per visibility regime instead of
asserting it, and this docstring says so rather than pretending otherwise.

Scores are oriented so that larger means more likely damaged.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional, Sequence, Tuple

import numpy as np
from scipy.stats import beta

ACTION_NAMES = ("no damage", "damage", "defer")
NO_DAMAGE, DAMAGE, DEFER = 0, 1, 2


@dataclass(frozen=True)
class Rule:
    """A calibrated three-way decision rule.

    clear_below and damage_above are thresholds on the damage score. certified
    records whether a certificate was obtained at all; a rule that clears nothing
    is the honest answer when the calibration sample cannot support the bound.
    """

    clear_below: float
    damage_above: float
    alpha: float
    delta: float
    n_calibration: int
    certified: bool

    def decide(self, scores: Sequence[float]) -> np.ndarray:
        return decide(scores, self.clear_below, self.damage_above)

    def defer_fraction(self, scores: Sequence[float]) -> float:
        return float(np.mean(self.decide(scores) == DEFER))


def decide(
    scores: Sequence[float], clear_below: float, damage_above: float
) -> np.ndarray:
    """Map scores to action codes: 0 clear, 1 flag, 2 defer."""
    s = np.asarray(scores, dtype=float)
    if damage_above < clear_below:
        raise ValueError("damage threshold must not sit below the clear threshold")
    return np.where(
        s >= damage_above, DAMAGE, np.where(s < clear_below, NO_DAMAGE, DEFER)
    )


def _cp_upper(k: float, n: float, delta: float) -> float:
    """Clopper-Pearson upper bound on a binomial rate, safe for tiny samples."""
    if n <= 0 or k >= n:
        return 1.0
    return float(beta.ppf(1.0 - delta, k + 1.0, n - k))


def _candidate_thresholds(s: np.ndarray, max_candidates: int) -> np.ndarray:
    """A monotone grid of candidate clear thresholds, deduplicated."""
    if s.size <= max_candidates:
        return np.unique(s)
    grid = np.quantile(s, np.linspace(0.0, 0.995, max_candidates))
    return np.unique(grid)


def calibrate_clear_threshold(
    scores: Sequence[float],
    labels: Sequence[bool],
    alpha: float,
    delta: float = 0.1,
    min_accepted: int = 20,
    max_candidates: int = 400,
) -> Tuple[float, bool]:
    """Largest clear threshold whose missed-damage rate is certified at alpha.

    Returns (threshold, certified). A non-certified result returns -inf, meaning
    nothing is cleared: defer absorbs the whole range, which is the correct
    behaviour when the calibration sample cannot support the claim.
    """
    s = np.asarray(scores, dtype=float)
    y = np.asarray(labels, dtype=bool)
    if s.shape != y.shape:
        raise ValueError("scores and labels must have the same shape")
    if not 0.0 < alpha < 1.0:
        raise ValueError("alpha must lie in (0, 1)")

    candidates = _candidate_thresholds(s, max_candidates)
    per_test_delta = delta / max(len(candidates), 1)

    best = -np.inf
    certified = False

    for lam in candidates:
        selected = s < lam
        n_sel = int(selected.sum())
        if n_sel < min_accepted:
            continue
        k_sel = int(y[selected].sum())
        if _cp_upper(k_sel, n_sel, per_test_delta) <= alpha:
            best = float(lam)
            certified = True

    return best, certified


def calibrate_clear_threshold_weighted(
    scores: Sequence[float],
    labels: Sequence[bool],
    weights: Sequence[float],
    alpha: float,
    delta: float = 0.1,
    min_effective: float = 20.0,
    max_candidates: int = 400,
) -> Tuple[float, bool]:
    """Weighted counterpart of calibrate_clear_threshold.

    weights are density ratios p_deploy(x) / p_calibration(x). Counts are replaced
    by weighted counts and the sample size by the effective sample size
    (sum w)^2 / sum w^2, then the same simultaneous Clopper-Pearson bound is
    applied. This is conservative but approximate, as the module docstring states:
    use it to obtain a threshold, then verify the rate empirically.
    """
    s = np.asarray(scores, dtype=float)
    y = np.asarray(labels, dtype=bool)
    w = np.asarray(weights, dtype=float)
    if not (s.shape == y.shape == w.shape):
        raise ValueError("scores, labels and weights must have the same shape")
    if np.any(w < 0):
        raise ValueError("weights must be non-negative")

    candidates = _candidate_thresholds(s, max_candidates)
    per_test_delta = delta / max(len(candidates), 1)

    best = -np.inf
    certified = False

    for lam in candidates:
        selected = s < lam
        w_sel = w[selected]
        w_total = float(w_sel.sum())
        if w_total <= 0.0:
            continue
        n_eff = w_total ** 2 / float(np.sum(w_sel ** 2))
        if n_eff < min_effective:
            continue
        k_eff = float(w[selected & y].sum()) / (w_total / n_eff)
        if _cp_upper(np.ceil(k_eff), np.floor(n_eff), per_test_delta) <= alpha:
            best = float(lam)
            certified = True

    return best, certified


def calibrate_false_alarm_threshold(
    scores: Sequence[float],
    labels: Sequence[bool],
    beta: float,
    min_negatives: int = 20,
) -> float:
    """Score at which the false-alarm rate among intact regions is beta.

    Uses the conformal order statistic of the negative scores, so the guarantee is
    marginal over the calibration distribution and needs exchangeability. With too
    few negatives it returns +inf: never flag, and let the defer band work.
    """
    if not 0.0 < beta < 1.0:
        raise ValueError("beta must lie in (0, 1)")
    s = np.asarray(scores, dtype=float)
    y = np.asarray(labels, dtype=bool)
    negatives = np.sort(s[~y])
    n = negatives.size
    if n < min_negatives:
        return np.inf
    rank = int(np.ceil((1.0 - beta) * (n + 1)))
    rank = min(max(rank, 1), n)
    return float(negatives[rank - 1])


def calibrate_three_way(
    scores: Sequence[float],
    labels: Sequence[bool],
    alpha: float,
    delta: float = 0.1,
    false_alarm: float = 0.05,
    weights: Optional[Sequence[float]] = None,
    min_accepted: int = 20,
) -> Rule:
    """Calibrate both thresholds: alpha on missed damage, false_alarm on flags."""
    s = np.asarray(scores, dtype=float)
    y = np.asarray(labels, dtype=bool)

    if weights is None:
        clear_below, certified = calibrate_clear_threshold(
            s, y, alpha=alpha, delta=delta, min_accepted=min_accepted
        )
    else:
        clear_below, certified = calibrate_clear_threshold_weighted(
            s, y, weights, alpha=alpha, delta=delta, min_effective=float(min_accepted)
        )

    damage_above = calibrate_false_alarm_threshold(s, y, beta=false_alarm)
    if np.isfinite(damage_above) and damage_above <= clear_below:
        damage_above = clear_below

    return Rule(
        clear_below=float(clear_below),
        damage_above=float(damage_above),
        alpha=float(alpha),
        delta=float(delta),
        n_calibration=int(s.size),
        certified=bool(certified),
    )


def empirical_missed_rate(
    scores: Sequence[float], labels: Sequence[bool], rule: Rule
) -> float:
    """Missed-damage rate among cleared regions; nan when nothing is cleared."""
    codes = rule.decide(scores)
    cleared = codes == NO_DAMAGE
    if not cleared.any():
        return float("nan")
    return float(np.mean(np.asarray(labels, dtype=bool)[cleared]))
