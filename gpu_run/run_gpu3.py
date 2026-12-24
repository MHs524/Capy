"""Hard benchmark: does masked cross-modal pretraining buy label efficiency?

Why this file exists
--------------------
The first version of this experiment (run_gpu.py, run_gpu2.py) saturated: every
method at every label budget scored IoU 0.998-1.000 with zero missed damage, and
eight labelled scenes were enough to reach 0.998 on unseen test scenes. That is
not a good detector, it is an invertible task. In that generator the acoustic
image was an algebraic function of the label,

    sono = 0.12 + 0.65 * rim(mask) + 0.18 * mask - 0.25 * shadow(mask)

so the label could be read back off the image, the Bayes error was zero, and no
label budget could change the score. The comparison had nothing to measure.

This file removes the invertibility:

  * defects are visible in the optical image with p=0.75 and in the acoustic
    image with p=0.75, independently, so some defects are invisible in both
  * marine fouling shows up in the optical image only and is not a defect
  * weld beads / structural echoes show up in the acoustic image only and are
    not a defect
  * defect contrast is low and depth-attenuated, radii run down to one pixel
  * the acoustic image is speckle-limited and misregistered by up to 2 px

Now the label is not a function of either image alone: a single-modality model
must call fouling (or weld) damage, and only agreement between modalities
separates the two. Whether unlabelled cross-modal pretraining buys labels is
therefore a real question, and single-modality arms are reported so the fusion
claim can fail.

Modes
-----
    --scenes hard    the benchmark above (default)
    --scenes easy    the original v1 generator, kept as the control that shows
                     the saturation

Usage
-----
    python run_gpu3.py --out hard            # full run, GPU or CPU
    python run_gpu3.py --out smoke --quick   # pipeline check, ~1 min

Outputs, in --out: results.csv, summary.csv, table.tex, curve.png, run.json.

Seeds are deterministic in the seed index, so the same seed in a one-seed slice and
in a three-seed run follows the same data and the same initialisation. The numbers
are not bit-identical, though: two independent productions of the same seed differ
by up to 0.006 IoU, because CPU reductions do not associate the same way run to run.
Treat anything below about 0.01 IoU as the floor of this benchmark, not as an effect.
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import os
import sys
import time
from typing import Dict, List, Tuple

import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F

C_PER_CHANNEL = (0.40, 0.25, 0.15)
B_INF = 0.10
P_VISIBLE = 0.75


# ----------------------------------------------------------------------------
# Physics
# ----------------------------------------------------------------------------
def render_optical(radiance: torch.Tensor, depth: torch.Tensor) -> torch.Tensor:
    c = torch.tensor(C_PER_CHANNEL, device=radiance.device).view(1, 3, 1, 1)
    t = torch.exp(-c * depth)
    return torch.clamp(radiance * t + B_INF * (1.0 - t), 0.0, 1.0)


def _blur3(x: torch.Tensor) -> torch.Tensor:
    k = torch.tensor([1.0, 2.0, 1.0], device=x.device)
    k = (k[:, None] * k[None, :]) / 16.0
    w = k.expand(x.shape[1], 1, 3, 3)
    return F.conv2d(F.pad(x, (1, 1, 1, 1), mode="replicate"), w, groups=x.shape[1])


def _speckle(mean_intensity: torch.Tensor, looks: int) -> torch.Tensor:
    shape = torch.full_like(mean_intensity, float(looks))
    gamma = torch.distributions.Gamma(shape, torch.ones_like(shape)).sample()
    return (gamma / float(looks)) * mean_intensity.clamp_min(1e-4)


def _shift(x: torch.Tensor, max_px: int, gen: torch.Generator) -> torch.Tensor:
    if max_px <= 0:
        return x
    size = x.shape[-1]
    out = x.clone()
    for i in range(x.shape[0]):
        dy = int(torch.randint(-max_px, max_px + 1, (1,), generator=gen).item())
        dx = int(torch.randint(-max_px, max_px + 1, (1,), generator=gen).item())
        padded = F.pad(x[i:i + 1], (max_px,) * 4, mode="replicate")
        out[i] = padded[0, :, max_px - dy:max_px - dy + size, max_px - dx:max_px - dx + size]
    return out


# ----------------------------------------------------------------------------
# Scene elements
# ----------------------------------------------------------------------------
def _grid(size: int, device: torch.device):
    yy, xx = torch.meshgrid(
        torch.arange(size, dtype=torch.float32, device=device),
        torch.arange(size, dtype=torch.float32, device=device),
        indexing="ij",
    )
    return yy, xx


def _ellipses(
    n: int, size: int, gen: torch.Generator, *, count: int, rmin: int, rmax: int
) -> torch.Tensor:
    yy, xx = _grid(size, torch.device("cpu"))
    mask = torch.zeros(n, 1, size, size)
    for i in range(n):
        k = int(torch.randint(1, count + 1, (1,), generator=gen).item())
        for _ in range(k):
            cy = torch.randint(size // 6, size - size // 6, (1,), generator=gen).item()
            cx = torch.randint(size // 6, size - size // 6, (1,), generator=gen).item()
            ry = torch.randint(rmin, rmax + 1, (1,), generator=gen).item()
            rx = torch.randint(rmin, rmax + 1, (1,), generator=gen).item()
            spot = (((yy - cy) / ry) ** 2 + ((xx - cx) / rx) ** 2) <= 1.0
            mask[i, 0] = torch.clamp(mask[i, 0] + spot.float(), 0.0, 1.0)
    return mask


def _bars(
    n: int, size: int, gen: torch.Generator, *, count: int, thickness: int
) -> torch.Tensor:
    """Thin bright lines: weld beads and structural echoes, acoustic clutter only."""
    yy, xx = _grid(size, torch.device("cpu"))
    mask = torch.zeros(n, 1, size, size)
    for i in range(n):
        k = int(torch.randint(1, count + 1, (1,), generator=gen).item())
        for _ in range(k):
            cy = torch.randint(size // 6, size - size // 6, (1,), generator=gen).item()
            cx = torch.randint(size // 6, size - size // 6, (1,), generator=gen).item()
            theta = float(torch.rand(1, generator=gen).item() * math.pi)
            half = float(torch.randint(size // 10, size // 3, (1,), generator=gen).item())
            u, v = yy - cy, xx - cx
            along = u * math.cos(theta) + v * math.sin(theta)
            perp = -u * math.sin(theta) + v * math.cos(theta)
            bar = (along.abs() <= half) & (perp.abs() <= float(thickness))
            mask[i, 0] = torch.clamp(mask[i, 0] + bar.float(), 0.0, 1.0)
    return mask


# ----------------------------------------------------------------------------
# Scene generators
# ----------------------------------------------------------------------------
def make_scene(
    n: int,
    size: int,
    seed: int,
    device: torch.device,
    mode: str = "hard",
    defect_free: float = 0.0,
) -> Tuple[torch.Tensor, torch.Tensor, torch.Tensor]:
    """Return (optical, sono, mask) on `device`. `mask` is the defect ground truth."""
    gen = torch.Generator().manual_seed(seed)
    base = 0.55 + 0.10 * torch.rand(n, 1, size, size, generator=gen)
    base = base + 0.03 * torch.randn(n, 1, size, size, generator=gen)

    if mode == "easy":
        mask = _ellipses(n, size, gen, count=2, rmin=max(2, size // 20), rmax=max(3, size // 8))
        radiance = (base * 0.9 + 0.28 * mask).clamp(0.0, 1.0)
        depth = 0.6 + 0.6 * torch.rand(n, 1, 1, 1, generator=gen)
        optical = render_optical(radiance.repeat(1, 3, 1, 1), depth.expand(n, 1, size, size))
        rim = torch.clamp(F.max_pool2d(mask, 3, 1, 1) - mask, 0.0, 1.0)
        shadow = torch.clamp(F.max_pool2d(mask, 5, 1, 2) - mask, 0.0, 1.0)
        sono = 0.12 + 0.65 * rim + 0.18 * mask - 0.25 * shadow
        sono = _speckle(sono, looks=4).clamp(0.0, 4.0)
        return optical.to(device), (sono / sono.mean((1, 2, 3), keepdim=True).clamp_min(1e-4) * 0.5).to(device), mask.to(device)

    mask = _ellipses(n, size, gen, count=3, rmin=1, rmax=max(2, size // 10))
    if defect_free > 0.0:
        intact = (torch.rand(n, 1, 1, 1, generator=gen) >= defect_free).float()
        mask = mask * intact
    fouling = _ellipses(n, size, gen, count=3, rmin=max(2, size // 12), rmax=max(3, size // 5))
    welds = _bars(n, size, gen, count=2, thickness=max(1, size // 32))

    vis_o = (torch.rand(n, 1, 1, 1, generator=gen) < P_VISIBLE).float()
    vis_s = (torch.rand(n, 1, 1, 1, generator=gen) < P_VISIBLE).float()

    depth = 0.6 + 2.6 * torch.rand(n, 1, 1, 1, generator=gen)
    gain = 0.85 + 0.30 * torch.rand(n, 1, 1, 1, generator=gen)
    radiance = base * gain + 0.30 * fouling + 0.08 * mask * vis_o
    optical = render_optical(radiance.clamp(0.0, 1.0).repeat(1, 3, 1, 1), depth.expand(n, 1, size, size))
    optical = _blur3(optical)

    rim = torch.clamp(F.max_pool2d(mask, 3, 1, 1) - mask, 0.0, 1.0)
    sono = 0.12 + 0.22 * rim * vis_s + 0.10 * mask * vis_s + 0.55 * welds
    sono = _speckle(sono, looks=3).clamp(0.0, 4.0)
    sono = _shift(sono, max_px=max(1, size // 32), gen=gen)
    mean = sono.mean(dim=(1, 2, 3), keepdim=True).clamp_min(1e-4)

    return optical.to(device), (sono / mean * 0.5).to(device), mask.to(device)


# ----------------------------------------------------------------------------
# Model: two stems, shared fusion, one head. Single-modality arms zero a channel.
# ----------------------------------------------------------------------------
class PairedNet(nn.Module):
    def __init__(self, width: int = 24):
        super().__init__()
        self.opt_stem = nn.Sequential(
            nn.Conv2d(3, width, 3, padding=1), nn.GroupNorm(4, width), nn.ReLU(),
            nn.Conv2d(width, width, 3, padding=1), nn.GroupNorm(4, width), nn.ReLU(),
        )
        self.son_stem = nn.Sequential(
            nn.Conv2d(1, width, 3, padding=1), nn.GroupNorm(4, width), nn.ReLU(),
            nn.Conv2d(width, width, 3, padding=1), nn.GroupNorm(4, width), nn.ReLU(),
        )
        self.fuse = nn.Sequential(
            nn.Conv2d(2 * width, 2 * width, 3, padding=1), nn.GroupNorm(8, 2 * width),
            nn.ReLU(), nn.Conv2d(2 * width, 2 * width, 3, padding=1),
            nn.GroupNorm(8, 2 * width), nn.ReLU(),
        )
        self.head = nn.Conv2d(2 * width, 1, 1)
        self.sonar_decoder = nn.Sequential(
            nn.Conv2d(2 * width, width, 3, padding=1), nn.ReLU(), nn.Conv2d(width, 1, 1),
        )

    def forward(self, optical: torch.Tensor, sono: torch.Tensor):
        z = self.fuse(torch.cat([self.opt_stem(optical), self.son_stem(sono)], dim=1))
        return self.head(z), self.sonar_decoder(z), z


def _ablate(optical: torch.Tensor, sono: torch.Tensor, mode: str):
    if mode == "optical":
        return optical, torch.zeros_like(sono)
    if mode == "sonar":
        return torch.zeros_like(optical), sono
    return optical, sono


# ----------------------------------------------------------------------------
# Objectives
# ----------------------------------------------------------------------------
def _dice_loss(logits: torch.Tensor, target: torch.Tensor) -> torch.Tensor:
    p = torch.sigmoid(logits)
    num = 2.0 * (p * target).sum(dim=(2, 3)) + 1.0
    den = p.sum(dim=(2, 3)) + target.sum(dim=(2, 3)) + 1.0
    return 1.0 - (num / den).mean()


def masked_pretrain(
    model: PairedNet, *, device, size: int, steps: int, batch: int, lr: float,
    seed: int, mode: str, mask_ratio: float = 0.4,
) -> List[float]:
    opt = torch.optim.AdamW(model.parameters(), lr=lr)
    losses: List[float] = []
    model.train()
    for step in range(steps):
        optical, sono, _ = make_scene(batch, size, seed + step, device, mode)
        patch = max(2, int(round(math.sqrt(mask_ratio) * size)))
        masked = sono.clone()
        keep: List[torch.Tensor] = []
        for i in range(batch):
            y0 = int(torch.randint(0, size - patch + 1, (1,)))
            x0 = int(torch.randint(0, size - patch + 1, (1,)))
            masked[i, :, y0:y0 + patch, x0:x0 + patch] = 0.0
            g = torch.zeros(size, size, device=device)
            g[y0:y0 + patch, x0:x0 + patch] = 1.0
            keep.append(g)
        maskmap = torch.stack(keep).unsqueeze(1)
        _, recon, _ = model(optical, masked)
        target = sono / sono.mean().clamp_min(1e-4)
        loss = ((recon - target) ** 2 * maskmap).sum() / maskmap.sum().clamp_min(1.0)
        opt.zero_grad(set_to_none=True)
        loss.backward()
        opt.step()
        losses.append(float(loss.detach()))
    return losses


def finetune(
    model: PairedNet, pool: Tuple[torch.Tensor, torch.Tensor, torch.Tensor], *,
    device, n_labels: int, steps: int, batch: int, lr: float, seed: int, mode: str,
) -> float:
    """Train on at most n_labels pairs from a fixed pool: the budget is real."""
    optical, sono, mask = pool
    n = min(n_labels, optical.shape[0])
    gen = torch.Generator().manual_seed(seed)
    opt = torch.optim.AdamW(model.parameters(), lr=lr)
    model.train()
    last = float("nan")
    for _ in range(steps):
        idx = torch.randperm(n, generator=gen)[:min(batch, n)].to(device)
        a, b = _ablate(optical[idx], sono[idx], mode)
        logits, _, _ = model(a, b)
        target = mask[idx]
        pos = target.mean().clamp(1e-4, 0.5)
        weight = ((1.0 - pos) / pos).clamp(1.0, 20.0)
        loss = F.binary_cross_entropy_with_logits(logits, target, pos_weight=weight)
        loss = loss + _dice_loss(logits, target)
        opt.zero_grad(set_to_none=True)
        loss.backward()
        opt.step()
        last = float(loss.detach())
    return last


@torch.no_grad()
def evaluate(
    model: PairedNet, data: Tuple[torch.Tensor, torch.Tensor, torch.Tensor], mode: str
) -> Dict[str, float]:
    model.eval()
    optical, sono, mask = data
    a, b = _ablate(optical, sono, mode)
    logits, _, _ = model(a, b)
    pred = (torch.sigmoid(logits) > 0.5).float()

    inter = (pred * mask).sum().item()
    union = ((pred + mask) > 0.5).float().sum().item()
    iou_micro = 1.0 if union == 0 else inter / union

    per_scene, missed, found, defects = [], 0, 0, 0
    for i in range(mask.shape[0]):
        truth, guess = mask[i, 0], pred[i, 0]
        u = ((truth + guess) > 0.5).float().sum().item()
        per_scene.append(1.0 if u == 0 else (truth * guess).sum().item() / u)
        area = truth.sum().item()
        if area == 0:
            continue
        defects += 1
        hit = (truth * guess).sum().item()
        if hit < 0.1 * area:
            missed += 1
        if hit > 0.3 * area:
            found += 1

    return {
        "pred_pos": float(pred.mean()),
        "iou_micro": float(iou_micro),
        "iou_scene": float(np.mean(per_scene)),
        "missed_rate": float(missed / defects) if defects else float("nan"),
        "recall_30": float(found / defects) if defects else float("nan"),
    }


# ----------------------------------------------------------------------------
# Driver
# ----------------------------------------------------------------------------
def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default="hard")
    ap.add_argument("--scenes", choices=["hard", "easy"], default="hard")
    ap.add_argument("--modes", nargs="+", default=["fusion", "optical", "sonar"])
    ap.add_argument("--size", type=int, default=64)
    ap.add_argument("--labels", type=int, nargs="+", default=[8, 32, 128, 512])
    ap.add_argument("--pool-size", type=int, default=512,
                    help="scenes in the training pool, fixed so that a run at one budget "
                         "and a run across several budgets see the same data")
    ap.add_argument("--seeds", type=int, default=3)
    ap.add_argument("--seed-start", type=int, default=0,
                    help="first seed index; run seeds as separate slices and they merge")
    ap.add_argument("--pretrain-steps", type=int, default=400)
    ap.add_argument("--finetune-steps", type=int, default=300)
    ap.add_argument("--batch", type=int, default=16)
    ap.add_argument("--lr", type=float, default=2e-3)
    ap.add_argument("--width", type=int, default=24)
    ap.add_argument("--threads", type=int, default=4)
    ap.add_argument("--device", choices=["auto", "cpu", "cuda"], default="auto")
    ap.add_argument("--pretrain-scenes", choices=["same", "clean"], default="same",
                    help="'clean' pretrains on clutter-free pairs (no fouling, no weld echo) "
                         "while fine-tuning and evaluation stay on --scenes")
    ap.add_argument("--quick", action="store_true", help="one-minute pipeline check")
    args = ap.parse_args()

    if args.quick:
        args.size, args.labels, args.seeds, args.modes = 32, [8], 1, ["fusion"]
        args.pretrain_steps, args.finetune_steps, args.batch, args.width = 20, 20, 4, 8

    if args.device == "cuda" and not torch.cuda.is_available():
        print("requested cuda but none is visible; using cpu")
        args.device = "cpu"
    device = torch.device(("cuda" if torch.cuda.is_available() else "cpu") if args.device == "auto" else args.device)
    torch.set_num_threads(max(1, args.threads))
    os.makedirs(args.out, exist_ok=True)
    started = time.time()
    print(f"device: {device} | scenes: {args.scenes} | modes: {', '.join(args.modes)}")

    pool_size = max(args.pool_size, max(args.labels), args.batch)
    test_set = make_scene(128, args.size, 999_999, device, args.scenes)
    print(f"fixed test set {test_set[0].shape[0]} scenes, fixed pool {pool_size} per seed")

    rows: List[Dict[str, object]] = []
    for seed in range(args.seed_start, args.seed_start + args.seeds):
        torch.manual_seed(seed)
        np.random.seed(seed)
        pool = make_scene(pool_size, args.size, seed * 7_919 + 1, device, args.scenes)

        pretrained = PairedNet(args.width).to(device)
        if "fusion" in args.modes:
            print(f"\nseed {seed + 1}/{args.seeds}: masked pretraining "
                  f"{args.pretrain_steps} steps on {args.pretrain_scenes} pairs")
            losses = masked_pretrain(
                pretrained, device=device, size=args.size, steps=args.pretrain_steps,
                batch=args.batch, lr=args.lr, seed=seed * 1000,
                mode="easy" if args.pretrain_scenes == "clean" else args.scenes,
            )
            print(f"  pretrain loss {losses[0]:.4f} -> {losses[-1]:.4f}")

        for mode in args.modes:
            arms = ["scratch", "pretrained"] if mode == "fusion" else ["scratch"]
            for method in arms:
                for n_labels in args.labels:
                    torch.manual_seed(seed)
                    model = PairedNet(args.width).to(device)
                    if method == "pretrained":
                        model.load_state_dict(pretrained.state_dict())
                    finetune(model, pool, device=device, n_labels=n_labels,
                             steps=args.finetune_steps, batch=args.batch, lr=args.lr,
                             seed=seed, mode=mode)
                    metrics = evaluate(model, test_set, mode)
                    rows.append({"scenes": args.scenes, "mode": mode, "method": method,
                                 "labels": n_labels, "seed": seed, **metrics})
                    print(f"  {mode:6s} {method:10s} labels {n_labels:4d}: "
                          f"IoU {metrics['iou_scene']:.3f} | missed {metrics['missed_rate']:.3f}"
                          f" | positive {metrics['pred_pos']:.3f}")

    fieldnames = ["scenes", "mode", "method", "labels", "seed", "pred_pos",
                  "iou_micro", "iou_scene", "missed_rate", "recall_30"]
    with open(os.path.join(args.out, "results.csv"), "w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    summary: List[Dict[str, object]] = []
    for mode in args.modes:
        for method in ("scratch", "pretrained"):
            for n_labels in args.labels:
                sel = [r for r in rows if r["mode"] == mode and r["method"] == method
                       and r["labels"] == n_labels]
                if not sel:
                    continue
                ious = np.array([r["iou_scene"] for r in sel], dtype=float)
                se = float(ious.std(ddof=1) / math.sqrt(len(ious))) if len(ious) > 1 else float("nan")
                summary.append({
                    "mode": mode, "method": method, "labels": n_labels,
                    "iou_scene_mean": float(ious.mean()), "iou_scene_se": se,
                    "missed_mean": float(np.mean([r["missed_rate"] for r in sel])),
                    "recall30_mean": float(np.mean([r["recall_30"] for r in sel])),
                })
    with open(os.path.join(args.out, "summary.csv"), "w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(summary[0].keys()))
        writer.writeheader()
        writer.writerows(summary)

    def fmt(value: float, se: float) -> str:
        return f"{value:.3f}" if math.isnan(se) else f"{value:.3f} $\\pm$ {se:.3f}"

    head = " & ".join(r"\textbf{" + str(n) + "}" for n in args.labels)
    lines = [r"\begin{table}[htbp]", r"\centering",
             r"\caption{Label efficiency, per-scene IoU (mean $\pm$ s.e.) over "
             + str(args.seeds) + r" seeds, " + args.scenes + r" scenes.}",
             r"\label{tab:label-efficiency-" + args.scenes + "}", r"\small",
             r"\begin{tabular}{ll" + "c" * len(args.labels) + "}", r"\toprule",
             r"\textbf{Modalities} & \textbf{Training} & " + head + r" \\", r"\midrule"]
    for mode in args.modes:
        for method in ("scratch", "pretrained"):
            cells = []
            for n_labels in args.labels:
                row = next((s for s in summary if s["mode"] == mode and s["method"] == method
                            and s["labels"] == n_labels), None)
                cells.append(fmt(row["iou_scene_mean"], row["iou_scene_se"]) if row else "--")
            if not any(c != "--" for c in cells):
                continue
            label = {"fusion": "optical + acoustic", "optical": "optical only",
                     "sonar": "acoustic only"}[mode]
            tag = "pretrained" if method == "pretrained" else "scratch"
            lines.append(f"{label} & {tag} & " + " & ".join(cells) + r" \\")
        lines.append(r"\midrule")
    lines = lines[:-1] + [r"\bottomrule", r"\end{tabular}", r"\end{table}"]
    with open(os.path.join(args.out, "table.tex"), "w") as handle:
        handle.write("\n".join(lines) + "\n")

    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt

        fig, ax = plt.subplots(figsize=(4.4, 3.0))
        styles = {("fusion", "scratch"): ("o", "-"), ("fusion", "pretrained"): ("s", "-"),
                  ("optical", "scratch"): ("^", "--"), ("sonar", "scratch"): ("v", "--")}
        for key, (marker, ls) in styles.items():
            xs = [s["labels"] for s in summary if (s["mode"], s["method"]) == key]
            ys = [s["iou_scene_mean"] for s in summary if (s["mode"], s["method"]) == key]
            if xs:
                ax.plot(xs, ys, marker=marker, linestyle=ls, label=" ".join(key))
        ax.set_xscale("log")
        ax.set_xlabel("labelled pairs")
        ax.set_ylabel("per-scene IoU, held out")
        ax.legend(fontsize=7)
        fig.tight_layout()
        fig.savefig(os.path.join(args.out, "curve.png"), dpi=160)
    except Exception as exc:
        print(f"(plot skipped: {exc})")

    meta = {"device": str(device), "torch": torch.__version__, "config": vars(args),
            "wall_seconds": round(time.time() - started, 1)}
    with open(os.path.join(args.out, "run.json"), "w") as handle:
        json.dump(meta, handle, indent=2)
    print(f"\nwrote {args.out}/results.csv, summary.csv, table.tex, run.json"
          + (", curve.png" if os.path.exists(os.path.join(args.out, "curve.png")) else ""))
    print(f"wall time {meta['wall_seconds']} s")
    return 0


if __name__ == "__main__":
    sys.exit(main())
