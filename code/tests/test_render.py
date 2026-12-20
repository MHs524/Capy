import numpy as np
import pytest

from mhs.render import (
    WaterColumn,
    attenuation_slope,
    channel_contrast,
    plausibility_report,
    render,
    signal_to_background,
    simulate_speckle,
    speckle_statistics,
)

COASTAL = WaterColumn(c=(0.40, 0.25, 0.15), b_inf=0.10)


def textured(h=64, w=64, seed=0):
    rng = np.random.default_rng(seed)
    return np.clip(rng.random((h, w, 3)), 0.0, 1.0)


def test_zero_depth_is_the_identity():
    j = textured()
    out = render(j, np.zeros(j.shape[:2]), COASTAL)
    assert np.allclose(out, j, atol=1e-9)


def test_contrast_decays_with_range():
    j = textured()
    contrasts = [
        channel_contrast(render(j, np.full(j.shape[:2], d), COASTAL))[2]
        for d in (0.5, 1.0, 2.0, 4.0)
    ]
    assert contrasts == sorted(contrasts, reverse=True)


def test_red_decays_faster_than_blue():
    j = textured()
    near = channel_contrast(render(j, np.full(j.shape[:2], 1.0), COASTAL))
    far = channel_contrast(render(j, np.full(j.shape[:2], 3.0), COASTAL))
    assert (far[0] / near[0]) < (far[2] / near[2])


def test_bad_shapes_are_rejected():
    with pytest.raises(ValueError):
        render(np.zeros((4, 4)), np.zeros((4, 4)), COASTAL)
    with pytest.raises(ValueError):
        render(np.zeros((4, 4, 3)), np.zeros((5, 4)), COASTAL)


def test_radiance_range_is_enforced():
    with pytest.raises(ValueError):
        render(np.full((4, 4, 3), 1.5), np.zeros((4, 4)), COASTAL)


def test_invalid_columns_are_rejected():
    with pytest.raises(ValueError):
        WaterColumn(c=(0.2, 0.2))
    with pytest.raises(ValueError):
        WaterColumn(c=(0.0, 0.2, 0.3))
    with pytest.raises(ValueError):
        WaterColumn(c=(0.3, 0.2, 0.1), b_inf=-0.1)


def test_signal_to_background_matches_the_thesis_numbers():
    sbr = signal_to_background(1.0, COASTAL)
    assert np.allclose(sbr, [10.17, 17.60, 30.90], atol=0.05)


def test_recovered_attenuation_matches_the_column():
    j = textured(h=256, w=256, seed=1)
    depths = [0.5, 1.0, 2.0, 3.0, 4.0]
    stack = [render(j, np.full(j.shape[:2], d), COASTAL) for d in depths]
    report = plausibility_report(depths, stack, COASTAL.c, tolerance=0.25)
    assert report["passed"], report


def test_wrong_column_is_caught():
    j = textured(h=256, w=256, seed=2)
    depths = [0.5, 1.0, 2.0, 3.0, 4.0]
    stack = [render(j, np.full(j.shape[:2], d), COASTAL) for d in depths]
    wrong = WaterColumn(c=(0.10, 0.25, 0.60), b_inf=0.10)
    report = plausibility_report(depths, stack, wrong.c, tolerance=0.25)
    assert not report["passed"]


def test_speckle_coefficient_of_variation_is_one_over_root_looks():
    for looks in (1, 4, 16):
        stats = speckle_statistics(
            simulate_speckle(1.0, looks, shape=(512, 512), seed=3)
        )
        assert abs(stats["cv"] - 1.0 / np.sqrt(looks)) < 0.03, (looks, stats)


def test_contrast_measure_rejects_wrong_shape():
    with pytest.raises(ValueError):
        channel_contrast(np.zeros((4, 4)))


def test_slope_fit_needs_two_ranges():
    with pytest.raises(ValueError):
        attenuation_slope([1.0], [0.5])
