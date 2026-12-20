"""The water column as an explicit, auditable forward model.

Rendered pairs are training data only if the parameters that produced them are known
and exposed, so this module refuses to hide them: a WaterColumn is a value, the
render is a pure function of radiance, depth, and that value, and the signal-to-
background ratio is available as a diagnostic rather than buried in the image.

The model is the single-scattering approximation of Chapter 2:

    I = J * t + B_inf * (1 - t),    t = exp(-c * d),

with c in inverse metres per channel. It ignores multiple scattering, which is the
same approximation the thesis states in the text; a renderer that claims more than
its physics supports is worse than a simple one that says what it assumes.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Sequence

import numpy as np


@dataclass(frozen=True)
class WaterColumn:
    """Per-channel beam attenuation in 1/m, plus a scalar veiling light level.

    c is ordered red, green, blue and must decrease in that order for any water in
    which blue penetrates furthest; the constructor does not enforce that, because a
    deliberately wrong column is useful when testing that the validity checks catch
    it.
    """

    c: Sequence[float]
    b_inf: float = 0.1

    def __post_init__(self) -> None:
        if len(self.c) != 3:
            raise ValueError("c must have three entries, red to blue")
        if any(v <= 0.0 for v in self.c):
            raise ValueError("attenuation coefficients must be positive")
        if self.b_inf < 0.0:
            raise ValueError("veiling light must be non-negative")

    def transmission(self, depth: np.ndarray) -> np.ndarray:
        """Transmission per channel, shape (..., 3), for a depth map in metres."""
        d = np.asarray(depth, dtype=float)[..., None]
        return np.exp(-np.asarray(self.c, dtype=float) * d)


def render(
    radiance: np.ndarray, depth: np.ndarray, column: WaterColumn
) -> np.ndarray:
    """Apply the water column to scene radiance.

    radiance has shape (H, W, 3) in [0, 1]; depth has shape (H, W) in metres. The
    result is clipped to [0, 1], which is what a sensor records.
    """
    j = np.asarray(radiance, dtype=float)
    if j.ndim != 3 or j.shape[-1] != 3:
        raise ValueError("radiance must have shape (H, W, 3)")
    if np.asarray(depth).shape != j.shape[:2]:
        raise ValueError("depth must have shape (H, W) matching the radiance")
    if j.min() < 0.0 or j.max() > 1.0:
        raise ValueError("radiance must lie in [0, 1]")

    t = column.transmission(depth)
    observed = j * t + column.b_inf * (1.0 - t)
    return np.clip(observed, 0.0, 1.0)


def signal_to_background(depth: float, column: WaterColumn) -> np.ndarray:
    """Signal-to-background ratio per channel at a given depth (Chapter 2, eq. sbr).

    Uses a scene-to-veiling radiance ratio of five, the value used in the worked
    example; pass a different ratio through scene_ratio when needed.
    """
    return _sbr(depth, column, scene_ratio=5.0)


def _sbr(depth: float, column: WaterColumn, scene_ratio: float) -> np.ndarray:
    t = np.exp(-np.asarray(column.c, dtype=float) * float(depth))
    with np.errstate(divide="ignore", invalid="ignore"):
        return scene_ratio * t / (1.0 - t)
