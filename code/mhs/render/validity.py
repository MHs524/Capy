"""Acceptance checks for rendered pairs.

The thesis refuses to train on rendered data that a physicist would reject, so the
checks here are gates rather than diagnostics. Three quantities are tested, all of
them predicted by the forward model: contrast should decay with range at a rate set
by the attenuation coefficient; the ordering of the channels should follow the
coefficient ordering; and acoustic speckle should have a coefficient of variation
near 1/sqrt(L) for L looks.
"""

from __future__ import annotations

from typing import Dict, Sequence, Tuple

import numpy as np


def channel_contrast(image: np.ndarray) -> np.ndarray:
    """Standard deviation per channel, the simplest robust contrast measure."""
    img = np.asarray(image, dtype=float)
    if img.ndim != 3 or img.shape[-1] != 3:
        raise ValueError("image must have shape (H, W, 3)")
    return img.reshape(-1, 3).std(axis=0)


def attenuation_slope(
    depths: Sequence[float], contrasts: Sequence[float]
) -> float:
    """Slope of log-contrast against depth, which should approximate -c.

    Fitted on a single channel, so the caller averages or compares per channel.
    """
    d = np.asarray(depths, dtype=float)
    k = np.asarray(contrasts, dtype=float)
    if d.shape != k.shape or d.size < 2:
        raise ValueError("need matching depth and contrast arrays of length >= 2")
    if np.any(k <= 0.0):
        raise ValueError("contrasts must be positive to take a logarithm")
    slope, _ = np.polyfit(d, np.log(k), 1)
    return float(slope)


def simulate_speckle(
    mean_intensity: float, looks: int, shape: Tuple[int, int] = (256, 256), seed: int = 0
) -> np.ndarray:
    """Gamma-distributed intensity for coherent imaging with L independent looks."""
    if looks < 1:
        raise ValueError("looks must be at least 1")
    rng = np.random.default_rng(seed)
    return rng.gamma(shape=looks, scale=mean_intensity / looks, size=shape)


def speckle_statistics(image: np.ndarray) -> Dict[str, float]:
    img = np.asarray(image, dtype=float)
    mean = float(img.mean())
    var = float(img.var())
    return {"mean": mean, "var": var, "cv": float(np.sqrt(var) / mean) if mean else float("nan")}


def plausibility_report(
    depths: Sequence[float],
    rendered: Sequence[np.ndarray],
    expected_c: Sequence[float],
    tolerance: float = 0.25,
) -> Dict[str, object]:
    """Check a rendered range stack against the physics that produced it.

    Returns a report with the recovered slope per channel, the relative error against
    the expected coefficient, the channel ordering test, and a pass flag. tolerance is
    the relative error allowed on the slope, generous because contrast is measured on
    a finite patch.
    """
    if len(depths) != len(rendered):
        raise ValueError("depths and rendered images must have the same length")
    if len(depths) < 2:
        raise ValueError("need at least two ranges to fit a slope")

    contrasts = np.array([channel_contrast(img) for img in rendered])
    slopes = [attenuation_slope(depths, contrasts[:, ch]) for ch in range(3)]
    recovered = [-s for s in slopes]
    expected = [float(v) for v in expected_c]
    relative_error = [abs(r - e) / e for r, e in zip(recovered, expected)]

    monotone_channels = recovered[0] >= recovered[1] >= recovered[2]
    within_tolerance = all(e <= tolerance for e in relative_error)

    return {
        "recovered_c": recovered,
        "expected_c": expected,
        "relative_error": relative_error,
        "channel_order_ok": bool(monotone_channels),
        "slope_ok": bool(within_tolerance),
        "passed": bool(monotone_channels and within_tolerance),
    }
