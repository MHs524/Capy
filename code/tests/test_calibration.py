import numpy as np

from mhs.metrics import brier_score, expected_calibration_error, reliability_curve


def test_calibrated_probabilities_have_small_error():
    rng = np.random.default_rng(11)
    p = rng.random(20000)
    y = rng.random(20000) < p
    assert expected_calibration_error(p, y) < 0.02


def test_overconfidence_is_detected():
    rng = np.random.default_rng(12)
    p = rng.uniform(0.85, 1.0, size=20000)
    y = rng.random(20000) < 0.5
    assert expected_calibration_error(p, y) > 0.3


def test_reliability_curve_counts_sum_to_n():
    _, _, counts = reliability_curve([0.1, 0.4, 0.9], [False, True, True], bins=10)
    assert counts.sum() == 3


def test_brier_bounds():
    assert brier_score([1.0, 0.0], [True, False]) == 0.0
    assert brier_score([0.0, 1.0], [True, False]) == 1.0
