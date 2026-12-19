import numpy as np
import pytest
from scipy.stats import beta as beta_dist

from mhs.decisions import (
    DEFER,
    DAMAGE,
    NO_DAMAGE,
    calibrate_clear_threshold,
    calibrate_three_way,
    decide,
    empirical_missed_rate,
)


def synthetic(n, seed, shift=0.0, prevalence=0.3):
    rng = np.random.default_rng(seed)
    y = rng.random(n) < prevalence
    s = rng.normal(np.where(y, 0.9, -0.6) + shift, 1.0)
    return s, y


def turbid_scene(n, seed, beta_par, loss_pos, loss_neg, noise=0.7, prevalence=0.3):
    """Patches whose score degrades with a measurable acquisition covariate.

    Turbidity r attenuates the signal, and loss_pos / loss_neg let the defect and
    intact populations degrade differently, which is the case covariate weighting
    cannot repair.
    """
    rng = np.random.default_rng(seed)
    r = rng.beta(beta_par[0], beta_par[1], n)
    y = rng.random(n) < prevalence
    s = 1.2 * y - np.where(y, loss_pos, loss_neg) * r + rng.normal(0, noise, n)
    return r, s, y


def covariate_weights(r, test_beta_par=(5, 2), calibration_beta_par=(1, 1)):
    return beta_dist.pdf(r, *test_beta_par) / np.maximum(
        beta_dist.pdf(r, *calibration_beta_par), 1e-12
    )


def test_certified_rate_holds_on_exchangeable_data():
    s_cal, y_cal = synthetic(4000, seed=1)
    s_test, y_test = synthetic(4000, seed=2)
    rule = calibrate_three_way(s_cal, y_cal, alpha=0.05, delta=0.1)
    assert rule.certified
    rate = empirical_missed_rate(s_test, y_test, rule)
    assert rate <= 0.05 + 0.02, rate


def test_the_rule_still_clears_a_useful_share():
    s_cal, y_cal = synthetic(4000, seed=3)
    rule = calibrate_three_way(s_cal, y_cal, alpha=0.05, delta=0.1)
    cleared = np.mean(rule.decide(s_cal) == NO_DAMAGE)
    assert cleared > 0.05, cleared
    assert rule.defer_fraction(s_cal) > 0.0


def test_threshold_grows_with_tolerated_risk():
    s_cal, y_cal = synthetic(4000, seed=4)
    thresholds = [
        calibrate_clear_threshold(s_cal, y_cal, alpha=a)[0]
        for a in (0.01, 0.05, 0.1, 0.2)
    ]
    assert thresholds == sorted(thresholds)


def test_actions_partition_the_score_axis():
    codes = decide([-3.0, 0.0, 3.0], clear_below=-1.0, damage_above=2.0)
    assert codes.tolist() == [NO_DAMAGE, DEFER, DAMAGE]


def test_thresholds_must_be_ordered():
    with pytest.raises(ValueError):
        decide([0.0], clear_below=1.0, damage_above=-1.0)


def test_tiny_calibration_sample_defers_everything():
    s_cal, y_cal = synthetic(12, seed=5)
    rule = calibrate_three_way(s_cal, y_cal, alpha=0.05, min_accepted=20)
    assert not rule.certified
    assert np.all(rule.decide(s_cal) == DEFER)


def test_covariate_weighting_tracks_the_deployment_rate():
    """Weighting by the acquisition covariate estimates the shifted risk accurately.

    At a fixed threshold the plain calibration understates or overstates the
    deployment rate, while the weighted estimate should sit close to the truth.
    """
    r_cal, s_cal, y_cal = turbid_scene(9000, seed=41, beta_par=(1, 1), loss_pos=4.2, loss_neg=4.2)
    r_test, s_test, y_test = turbid_scene(9000, seed=42, beta_par=(5, 2), loss_pos=4.2, loss_neg=4.2)
    w = covariate_weights(r_cal)

    lam = -3.0
    plain_estimate = float(y_cal[s_cal < lam].mean())
    weighted_estimate = float(
        w[s_cal < lam][y_cal[s_cal < lam]].sum() / w[s_cal < lam].sum()
    )
    truth = float(y_test[s_test < lam].mean())

    assert abs(weighted_estimate - truth) < abs(plain_estimate - truth), (
        weighted_estimate,
        plain_estimate,
        truth,
    )


def test_weighting_cannot_repair_a_change_in_the_label_mechanism():
    """The boundary of the method, encoded so it cannot be forgotten.

    When turbidity destroys the defect signal but leaves intact surface almost
    unchanged, the relationship between score and label changes, not merely the
    distribution of the covariate. No reweighting of the calibration set can
    recover a bound in that regime; the same code that works elsewhere fails, by
    a wide margin. This is why the thesis pairs risk control with a shift detector
    and test-time recalibration rather than with weights alone.
    """
    r_cal, s_cal, y_cal = turbid_scene(9000, seed=51, beta_par=(1, 1), loss_pos=0.0, loss_neg=0.0)
    r_test, s_test, y_test = turbid_scene(9000, seed=52, beta_par=(5, 2), loss_pos=3.2, loss_neg=0.4)
    w = covariate_weights(r_cal)

    plain = calibrate_three_way(s_cal, y_cal, alpha=0.05)
    weighted = calibrate_three_way(s_cal, y_cal, alpha=0.05, weights=w)

    assert empirical_missed_rate(s_test, y_test, plain) > 0.2
    assert empirical_missed_rate(s_test, y_test, weighted) > 0.2
