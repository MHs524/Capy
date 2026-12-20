"""Masked modality modelling: the objective of Paper 1.

The idea is that correspondence between the optical and acoustic views of a surface
is learnable by asking the model to reconstruct the tokens of one modality from the
tokens of the other. Nothing here trains anything; these are the pieces a training
loop needs, small enough to test on a CPU and written so that a GPU run starts from a
checked objective rather than a hopeful one.
"""

from __future__ import annotations

import numpy as np

try:
    import torch
except Exception:  # pragma: no cover - torch is optional for the numpy paths
    torch = None


def mask_tokens(batch: int, tokens: int, ratio: float, seed: int = 0) -> np.ndarray:
    """Boolean mask of tokens to drop, shape (batch, tokens); True means masked.

    Masking is sampled per sample rather than per batch. A batch-wide mask lets the
    model see the same token from a neighbouring sample, which quietly reduces the
    task to denoising and is a common way to make a masked objective look easy.
    """
    if not 0.0 < ratio < 1.0:
        raise ValueError("ratio must lie in (0, 1)")
    if batch < 1 or tokens < 2:
        raise ValueError("need at least one sample and two tokens")
    rng = np.random.default_rng(seed)
    k = max(1, int(round(ratio * tokens)))
    mask = np.zeros((batch, tokens), dtype=bool)
    for b in range(batch):
        mask[b, rng.choice(tokens, size=k, replace=False)] = True
    return mask


def masked_reconstruction_loss(
    prediction: np.ndarray, target: np.ndarray, mask: np.ndarray
) -> float:
    """Mean squared error on the masked positions only.

    Accepts (batch, tokens, dim) or (batch, tokens). Unmasked tokens contribute
    nothing: they are visible inputs, and scoring them rewards copying.
    """
    pred = np.asarray(prediction, dtype=float)
    tgt = np.asarray(target, dtype=float)
    m = np.asarray(mask, dtype=bool)
    if pred.shape != tgt.shape:
        raise ValueError("prediction and target must have the same shape")
    if m.shape != pred.shape[:2]:
        raise ValueError("mask must match the batch and token dimensions")
    if not m.any():
        raise ValueError("mask selects no tokens")

    diff = pred - tgt
    if pred.ndim == 3:
        weighted = diff ** 2 * m[..., None]
        denom = m.sum() * pred.shape[-1]
    else:
        weighted = diff ** 2 * m
        denom = m.sum()
    return float(weighted.sum() / denom)


def torch_masked_loss(prediction, target, mask):
    """The same objective in torch, so the training loop and the tests agree.

    Returns a differentiable scalar. A mask that never carries gradient is the classic
    silent bug in a masked-modality implementation, and the test suite checks it.
    """
    if torch is None:
        raise RuntimeError("torch is not installed")
    if prediction.shape != target.shape:
        raise ValueError("prediction and target must have the same shape")
    m = mask.bool() if mask.dtype != torch.bool else mask
    diff = (prediction - target) ** 2
    if diff.dim() == 3:
        loss = (diff * m.unsqueeze(-1)).sum() / (m.sum() * diff.shape[-1])
    else:
        loss = (diff * m).sum() / m.sum()
    return loss
