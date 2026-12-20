import numpy as np
import pytest

from mhs.decisions.shift import (
    mmd_squared,
    permutation_test,
    residual_shift_report,
    residualise,
    shift_report,
)


def scene(n, seed, beta_par, extra=0.0, prevalence=0.30):
    """Covariate r, and a score that degrades with r.

    extra > 0 lets the defect population degrade faster than the intact one, which is
    the mechanism change that no reweighting can repair.
    """
    rng = np.random.default_rng(seed)
    r = rng.beta(beta_par[0], beta_par[1], n)
    y = rng.random(n) < prevalence
    s = 1.2 * y - 2.0 * r - extra * y * r + rng.normal(0, 0.7, n)
    return r, s


def fast_report(rc, rd, sc, sd):
    return shift_report(
        rc, rd, sc, sd, min_bin=40, n_permutations=60, seed=0
    )


def test_identical_samples_have_near_zero_mmd():
    x = np.random.default_rng(0).normal(size=(200, 1))
    stat, _ = mmd_squared(x, x)
    assert abs(stat) < 0.02


def test_permutation_p_value_is_a_probability():
    rng = np.random.default_rng(1)
    result = permutation_test(
        rng.normal(size=(80, 1)), rng.normal(size=(80, 1)), n_permutations=40
    )
    assert 0.0 < result["p_value"] <= 1.0


def test_covariate_shift_alone_does_not_flag_a_mechanism_change():
    rc, sc = scene(1500, 11, (1, 1))
    rd, sd = scene(1500, 12, (5, 2))
    report = fast_report(rc, rd, sc, sd)
    assert report.covariate_shift
    assert not report.mechanism_shift, report.summary()


def test_mechanism_change_is_flagged():
    rc, sc = scene(1500, 21, (1, 1))
    rd, sd = scene(1500, 22, (5, 2), extra=3.0)
    report = fast_report(rc, rd, sc, sd)
    assert report.covariate_shift
    assert report.mechanism_shift, report.summary()


def test_no_shift_flags_nothing():
    rc, sc = scene(1500, 31, (1, 1))
    rd, sd = scene(1500, 32, (1, 1))
    report = fast_report(rc, rd, sc, sd)
    assert not report.covariate_shift
    assert not report.mechanism_shift


def test_untested_bins_are_reported_rather_than_passed():
    rc, sc = scene(1500, 41, (1, 1))
    rd, sd = scene(60, 42, (6, 1))
    report = fast_report(rc, rd, sc, sd)
    untested = [b for b in report.within_bin if not b["tested"]]
    assert untested, "a sparse deployment sample should leave bins untested"
    assert "untested" in report.summary()


def test_mismatched_lengths_are_rejected():
    with pytest.raises(ValueError):
        shift_report([0.1, 0.2], [0.1, 0.3], [0.3, 0.4, 0.5], [0.5, 0.6])


def test_residualise_removes_a_linear_covariate_effect():
    rng = np.random.default_rng(7)
    r = rng.uniform(0.0, 1.0, 500)
    s = 3.0 * r + rng.normal(0.0, 0.1, 500)
    res_cal, res_dep = residualise(r, r, s, s)
    assert abs(float(res_cal.mean())) < 0.05
    assert abs(float(res_cal.std()) - 0.1) < 0.03


def test_residual_test_finds_a_mechanism_change():
    rc, sc = scene(1200, 61, (1, 1))
    rd, sd = scene(1200, 62, (5, 2), extra=3.0)
    report = residual_shift_report(rc, rd, sc, sd, n_permutations=60, seed=0)
    assert report["mechanism_shift"], report


def test_residual_test_documented_limitation():
    """The continuous alternative is worse than four hard bins in this regime.

    Kept as a test because the negative result is reported in the thesis: the fitted
    curve extrapolates into covariate regions where calibration is sparse, and the
    residuals there are large enough to raise false alarms. Four hard bins gave one
    false positive in eight; this gives two, so the binned test remains the gate.
    """
    rc, sc = scene(1200, 71, (1, 1))
    rd, sd = scene(1200, 72, (5, 2))
    report = residual_shift_report(rc, rd, sc, sd, n_permutations=60, seed=0)
    assert "residual" in report and "covariate" in report
