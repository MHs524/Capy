import numpy as np
import pytest

from mhs.models import mask_tokens, masked_reconstruction_loss


def test_mask_ratio_is_respected():
    mask = mask_tokens(batch=8, tokens=100, ratio=0.4, seed=0)
    assert mask.shape == (8, 100)
    per_sample = mask.sum(axis=1)
    assert per_sample.min() == 40
    assert per_sample.max() == 40


def test_mask_is_per_sample_not_per_batch():
    mask = mask_tokens(batch=4, tokens=64, ratio=0.5, seed=1)
    assert not np.array_equal(mask[0], mask[1])


def test_mask_is_deterministic_for_a_seed():
    a = mask_tokens(batch=2, tokens=32, ratio=0.3, seed=9)
    b = mask_tokens(batch=2, tokens=32, ratio=0.3, seed=9)
    assert np.array_equal(a, b)


def test_loss_ignores_unmasked_positions():
    target = np.zeros((1, 4, 2))
    prediction = np.zeros((1, 4, 2))
    prediction[0, 0] = 10.0
    mask = np.array([[True, False, False, False]])
    assert masked_reconstruction_loss(prediction, target, mask) == pytest.approx(100.0)
    mask = np.array([[False, True, False, False]])
    assert masked_reconstruction_loss(prediction, target, mask) == 0.0


def test_loss_is_zero_for_a_perfect_prediction():
    t = np.random.default_rng(0).random((2, 8))
    m = mask_tokens(batch=2, tokens=8, ratio=0.5, seed=2)
    assert masked_reconstruction_loss(t, t, m) == pytest.approx(0.0)


def test_empty_mask_is_rejected():
    with pytest.raises(ValueError):
        masked_reconstruction_loss(
            np.zeros((1, 4)), np.zeros((1, 4)), np.zeros((1, 4), dtype=bool)
        )


def test_bad_ratio_is_rejected():
    with pytest.raises(ValueError):
        mask_tokens(batch=1, tokens=8, ratio=1.5)


def test_torch_loss_is_differentiable():
    torch = pytest.importorskip("torch")
    from mhs.models.mmm import torch_masked_loss

    pred = torch.zeros(1, 4, 2, requires_grad=True)
    target = torch.ones(1, 4, 2)
    mask = torch.tensor([[True, False, False, False]])
    loss = torch_masked_loss(pred, target, mask)
    loss.backward()
    assert pred.grad is not None
    assert float(pred.grad[0, 0].abs().sum()) > 0
