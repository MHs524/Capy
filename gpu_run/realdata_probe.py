"""First look at whether the acoustic view helps on real paired captures.

RGBS2K pairs are temporal, not spatial (mask IoU between the two modalities is 0
in 50 of 60 pairs), so this is not a registered-fusion experiment. It asks the
weaker question that the corpus can still answer: given a downsampled optical
frame and the acoustic frame recorded at the same moment, does adding the
acoustic branch improve localisation of the annotated object in the optical
mask, over optics alone?

Frames are 1920x1080 (RGB) and 2304x1238 (sonar) with different fields of view,
so both are resized to a common square; that destroys the true geometry and is
stated in the output rather than hidden.

    python gpu_run/realdata_probe.py --root data/raw/rgbs2k_subset --out real
    python gpu_run/realdata_probe.py --quick

Writes real/probe.csv and table.tex.
"""

from __future__ import annotations

import argparse
import csv
import glob
import os
import sys
import time

import numpy as np
import torch
import torch.nn.functional as F
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import run_gpu3 as rg  # noqa: E402


def load_pairs(root: str, size: int, limit: int | None = None):
    stems = sorted(
        os.path.basename(p).rsplit("_", 1)[0]
        for p in glob.glob(os.path.join(root, "RGB", "Imgs", "*.png"))
    )
    if limit:
        stems = stems[:limit]
    rgb, son, msk = [], [], []
    for stem in stems:
        a = Image.open(os.path.join(root, "RGB", "Imgs", f"{stem}_RGB.png")).convert("RGB").resize((size, size))
        b = Image.open(os.path.join(root, "SNR", "Imgs", f"{stem}_SNR.pgm")).resize((size, size))
        m = Image.open(os.path.join(root, "RGB", "Msks", f"{stem}_RGB.tiff")).resize((size, size), Image.NEAREST)
        rgb.append(np.asarray(a, dtype=np.float32) / 255.0)
        bb = np.clip(np.asarray(b, dtype=np.float32), 0.0, None)
        bb = np.log1p(bb / max(float(bb.mean()), 1e-3))
        son.append(bb / max(bb.max(), 1e-3))
        msk.append((np.asarray(m, dtype=np.float32) > 0).astype(np.float32))
    optical = torch.from_numpy(np.stack(rgb)).permute(0, 3, 1, 2)
    sono = torch.from_numpy(np.stack(son))[:, None]
    mask = torch.from_numpy(np.stack(msk))[:, None]
    return optical, sono, mask, stems


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root", default="data/raw/rgbs2k_subset")
    ap.add_argument("--out", default="real")
    ap.add_argument("--size", type=int, default=128)
    ap.add_argument("--steps", type=int, default=300)
    ap.add_argument("--batch", type=int, default=8)
    ap.add_argument("--lr", type=float, default=1e-3)
    ap.add_argument("--width", type=int, default=16)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--max-pairs", type=int, default=0,
                    help="fix the pair set across seeds; 0 uses every pair on disk")
    ap.add_argument("--threads", type=int, default=4)
    ap.add_argument("--quick", action="store_true")
    args = ap.parse_args()

    if args.quick:
        args.size, args.steps, args.batch, args.width = 64, 40, 4, 8

    torch.set_num_threads(max(1, args.threads))
    os.makedirs(args.out, exist_ok=True)
    device = torch.device("cpu")
    started = time.time()

    optical, sono, mask, stems = load_pairs(args.root, args.size, args.max_pairs or None)
    n = optical.shape[0]
    print(f"{n} real pairs at {args.size}px; object area mean {mask.mean().item():.4f}")
    split = int(0.7 * n)
    tr = slice(0, split)
    te = slice(split, n)

    rows = []
    for mode in ("optical", "fusion"):
        torch.manual_seed(args.seed)
        model = rg.PairedNet(args.width).to(device)
        opt = torch.optim.AdamW(model.parameters(), lr=args.lr)
        model.train()
        gen = torch.Generator().manual_seed(args.seed)
        for _ in range(args.steps):
            idx = torch.randperm(split, generator=gen)[: args.batch]
            a, b = rg._ablate(optical[tr][idx], sono[tr][idx], mode)
            logits, _, _ = model(a, b)
            pos = mask[tr][idx].mean().clamp(1e-4, 0.5)
            weight = ((1 - pos) / pos).clamp(1.0, 20.0)
            loss = F.binary_cross_entropy_with_logits(logits, mask[tr][idx], pos_weight=weight)
            loss = loss + rg._dice_loss(logits, mask[tr][idx])
            opt.zero_grad(set_to_none=True)
            loss.backward()
            opt.step()

        model.eval()
        with torch.no_grad():
            a, b = rg._ablate(optical[te], sono[te], mode)
            logits, _, _ = model(a, b)
            pred = (torch.sigmoid(logits) > 0.5).float()
        ious = []
        for i in range(pred.shape[0]):
            p, t = pred[i, 0], mask[te][i, 0]
            u = ((p + t) > 0.5).float().sum().item()
            ious.append(1.0 if u == 0 else (p * t).sum().item() / u)
        rows.append({"mode": mode, "n_test": len(ious), "iou_mean": float(np.mean(ious)),
                     "iou_median": float(np.median(ious))})
        print(f"{mode:8s} per-scene IoU mean {rows[-1]['iou_mean']:.3f} median {rows[-1]['iou_median']:.3f}")

    with open(os.path.join(args.out, "probe.csv"), "w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)

    lines = [r"\begin{table}[htbp]", r"\centering",
             r"\caption{Real paired captures (RGBS2K), optical mask as the label, both frames"
             r" resized to a common square. The two modalities are not registered, so the"
             r" acoustic branch is being asked to help without geometric correspondence.}",
             r"\label{tab:real-probe}", r"\small", r"\begin{tabular}{lcc}", r"\toprule",
             r"\textbf{Input} & \textbf{Per-scene IoU} & \textbf{Median} \\", r"\midrule"]
    for r in rows:
        lines.append(f"{r['mode']} & {r['iou_mean']:.3f} & {r['iou_median']:.3f} \\\\")
    lines += [r"\bottomrule", r"\end{tabular}", r"\end{table}"]
    with open(os.path.join(args.out, "table.tex"), "w") as handle:
        handle.write("\n".join(lines) + "\n")

    print(f"wrote {args.out}/probe.csv, table.tex; wall {time.time() - started:.0f} s")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
