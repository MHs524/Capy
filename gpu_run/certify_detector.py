"""Detector to certificate: does the guarantee survive a real detector's scores?

Chapter 6 certifies a missed-damage bound on score distributions whose truth is
known by construction. This script closes the link to Chapter 5: it trains the
fused detector on rendered pairs, scores held-out scenes it has never seen, and
then applies the thesis's own risk-control procedure to those scores.

The mapping from segmentation to a decision is a per-scene one, because a
certificate is a statement about what the system clears:

    score  = max predicted damage probability in the scene   (larger = worse)
    label  = the scene contains a defect

Scenes are drawn with `--defect-free`, so most surfaces are intact and the
cleared set is not empty. Calibration scenes and deployment scenes are disjoint;
the threshold is certified on the first and its missed-damage rate measured on
the second.

    python gpu_run/certify_detector.py --out cert
    python gpu_run/certify_detector.py --out cert --quick

Writes cert/certificate.csv and cert/table.tex.
"""

from __future__ import annotations

import argparse
import csv
import math
import os
import sys
import time

import numpy as np
import torch

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "code"))

import run_gpu3 as rg  # noqa: E402
from mhs.decisions.risk_control import (  # noqa: E402
    Rule,
    calibrate_clear_threshold,
    empirical_missed_rate,
)


@torch.no_grad()
def score_scenes(model, data, mode: str = "fusion", chunk: int = 64) -> np.ndarray:
    model.eval()
    optical, sono, _ = data
    out = []
    for i in range(0, optical.shape[0], chunk):
        a, b = rg._ablate(optical[i:i + chunk], sono[i:i + chunk], mode)
        logits, _, _ = model(a, b)
        out.append(torch.sigmoid(logits).flatten(1).max(dim=1).values.cpu())
    return torch.cat(out).numpy()


def score_stream(model, *, n: int, size: int, seed: int, device, defect_free: float,
                 chunk: int = 250):
    """Score `n` scenes in chunks so a large calibration set fits in memory."""
    all_scores, all_labels = [], []
    done = 0
    while done < n:
        take = min(chunk, n - done)
        scenes = rg.make_scene(take, size, seed + done, device, "hard", defect_free=defect_free)
        all_scores.append(score_scenes(model, scenes))
        all_labels.append((scenes[2].flatten(1).sum(dim=1) > 0).cpu().numpy())
        done += take
    return np.concatenate(all_scores), np.concatenate(all_labels)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default="cert")
    ap.add_argument("--size", type=int, default=64)
    ap.add_argument("--labels", type=int, default=128)
    ap.add_argument("--steps", type=int, default=300)
    ap.add_argument("--batch", type=int, default=16)
    ap.add_argument("--lr", type=float, default=2e-3)
    ap.add_argument("--width", type=int, default=24)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--defect-free", type=float, default=0.6)
    ap.add_argument("--pool", type=int, default=512)
    ap.add_argument("--n-test", type=int, default=1000)
    ap.add_argument("--alphas", type=float, nargs="+", default=[0.02, 0.05, 0.10])
    ap.add_argument("--delta", type=float, default=0.1)
    ap.add_argument("--threads", type=int, default=4)
    ap.add_argument("--device", choices=["auto", "cpu", "cuda"], default="auto")
    ap.add_argument("--quick", action="store_true")
    args = ap.parse_args()

    if args.quick:
        args.size, args.steps, args.pool, args.n_test, args.width, args.batch = 32, 40, 64, 200, 8, 4

    device = torch.device(("cuda" if torch.cuda.is_available() else "cpu") if args.device == "auto" else args.device)
    torch.set_num_threads(max(1, args.threads))
    os.makedirs(args.out, exist_ok=True)
    started = time.time()
    print(f"device {device}, defect-free share {args.defect_free}, {args.n_test} held-out scenes")

    torch.manual_seed(args.seed)
    pool = rg.make_scene(args.pool, args.size, args.seed * 7_919 + 1, device,
                         "hard", defect_free=args.defect_free)
    model = rg.PairedNet(args.width).to(device)
    rg.finetune(model, pool, device=device, n_labels=args.labels, steps=args.steps,
                batch=args.batch, lr=args.lr, seed=args.seed, mode="fusion")

    scores, labels = score_stream(
        model, n=args.n_test, size=args.size, seed=424_242 + args.seed,
        device=device, defect_free=args.defect_free, chunk=250,
    )

    half = len(scores) // 2
    order = np.random.default_rng(args.seed).permutation(len(scores))
    cal, dep = order[:half], order[half:]
    print(f"damaged scenes: {labels.mean():.3f} of the sample; "
          f"{len(cal)} calibration, {len(dep)} deployment")

    rows = []
    for alpha in args.alphas:
        threshold, certified = calibrate_clear_threshold(
            scores[cal], labels[cal], alpha=alpha, delta=args.delta
        )
        rule = (
            Rule(clear_below=threshold, damage_above=threshold, alpha=alpha,
                 delta=args.delta, n_calibration=len(cal), certified=certified)
            if certified
            else None
        )
        if rule is None:
            rows.append({"alpha": alpha, "certified": False, "threshold": float("nan"),
                         "coverage": float("nan"), "missed": float("nan"), "ratio": float("nan")})
            print(f"  alpha {alpha:.2f}: not certifiable at this calibration size")
            continue
        cleared = np.asarray(scores[dep]) < threshold
        coverage = float(cleared.mean())
        missed = empirical_missed_rate(scores[dep], labels[dep], rule)
        rows.append({"alpha": alpha, "certified": True, "threshold": float(threshold),
                     "coverage": coverage, "missed": missed,
                     "ratio": float("nan") if not coverage else missed / alpha})
        print(f"  alpha {alpha:.2f}: threshold {threshold:.4f}, coverage {coverage:.3f}, "
              f"realised missed {missed:.3f} (target {alpha:.2f})")

    with open(os.path.join(args.out, "certificate.csv"), "w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)

    lines = [r"\begin{table}[htbp]", r"\centering",
             r"\caption{The certificate applied to a trained detector's scores on held-out"
             r" rendered scenes, rather than to synthetic scores. Coverage is the share of"
             r" deployment scenes cleared; realised is the missed-damage rate among them.}",
             r"\label{tab:detector-certificate}", r"\small",
             r"\begin{tabular}{cccc}", r"\toprule",
             r"\textbf{Target $\alpha$} & \textbf{Coverage} & \textbf{Realised missed} & \textbf{Certified} \\",
             r"\midrule"]
    for r in rows:
        if r["certified"] and not math.isnan(r["coverage"]):
            lines.append(f"{r['alpha']:.2f} & {r['coverage']:.3f} & {r['missed']:.3f} & yes \\\\")
        else:
            lines.append(f"{r['alpha']:.2f} & --- & --- & no \\\\")
    lines += [r"\bottomrule", r"\end{tabular}", r"\end{table}"]
    with open(os.path.join(args.out, "table.tex"), "w") as handle:
        handle.write("\n".join(lines) + "\n")

    print(f"\nwrote {args.out}/certificate.csv, table.tex; wall {time.time() - started:.0f} s")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
