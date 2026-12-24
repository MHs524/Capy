"""Does disagreement between the modalities make a better abstention score?

The pretraining claim died on the rendered benchmark (Chapter 5, ten seeds), and the
thesis needs a method-level contribution that survived. The candidate is the one the
benchmark was built to expose: when the two modalities disagree about a surface, the
system should say so rather than average the disagreement away.

This script tests that directly. Three detectors are trained on the same labelled pairs:

    optical only, acoustic only, fused

and three deferral scores are computed for every held-out scene:

    confidence   max damage probability of the fused model   (the usual choice)
    disagreement mean |p_optical - p_acoustic| over the scene
    combined     rank average of the two

Scenes are then cleared in order of each score, and the missed-damage rate among the
cleared scenes is reported at matched coverage. If disagreement carries information the
fusion confidence does not, it shows up as a lower missed rate at the same coverage.

    python gpu_run/disagreement_score.py --out disagree
    python gpu_run/disagreement_score.py --out disagree --quick

Writes disagree/selective.csv, table.tex, curve.png.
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

import run_gpu3 as rg  # noqa: E402

COVERAGES = (0.5, 0.7, 0.8, 0.9)


@torch.no_grad()
def scene_scores(model, scenes, mode: str) -> np.ndarray:
    """Per-scene maximum damage probability."""
    optical, sono, _ = scenes
    model.eval()
    a, b = rg._ablate(optical, sono, mode)
    logits, _, _ = model(a, b)
    return torch.sigmoid(logits).flatten(1).max(dim=1).values.cpu().numpy()


@torch.no_grad()
def scene_agreement(model_opt, model_son, scenes) -> np.ndarray:
    """Per-scene mean |p_optical - p_acoustic|, the disagreement signal."""
    optical, sono, _ = scenes
    model_opt.eval()
    model_son.eval()
    a, _ = rg._ablate(optical, sono, "optical")
    _, b = rg._ablate(optical, sono, "sonar")
    p_o = torch.sigmoid(model_opt(a, torch.zeros_like(sono))[0])
    p_s = torch.sigmoid(model_son(torch.zeros_like(optical), b)[0])
    return (p_o - p_s).abs().flatten(1).mean(dim=1).cpu().numpy()


def selective_curve(score: np.ndarray, labels: np.ndarray, coverages) -> dict:
    """Clear the scenes with the lowest score and report the missed rate per coverage."""
    order = np.argsort(score)
    out = {}
    for cov in coverages:
        k = max(1, int(round(cov * len(score))))
        cleared = order[:k]
        out[cov] = float(labels[cleared].mean())
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default="disagree")
    ap.add_argument("--size", type=int, default=64)
    ap.add_argument("--labels", type=int, default=128)
    ap.add_argument("--steps", type=int, default=300)
    ap.add_argument("--batch", type=int, default=16)
    ap.add_argument("--lr", type=float, default=2e-3)
    ap.add_argument("--width", type=int, default=24)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--defect-free", type=float, default=0.6)
    ap.add_argument("--pool", type=int, default=512)
    ap.add_argument("--n-test", type=int, default=2000)
    ap.add_argument("--threads", type=int, default=4)
    ap.add_argument("--device", choices=["auto", "cpu", "cuda"], default="auto")
    ap.add_argument("--quick", action="store_true")
    args = ap.parse_args()

    if args.quick:
        args.size, args.steps, args.pool, args.n_test = 32, 40, 64, 200
        args.width, args.batch = 8, 4

    device = torch.device(("cuda" if torch.cuda.is_available() else "cpu") if args.device == "auto" else args.device)
    torch.set_num_threads(max(1, args.threads))
    os.makedirs(args.out, exist_ok=True)
    started = time.time()

    torch.manual_seed(args.seed)
    pool = rg.make_scene(args.pool, args.size, args.seed * 7_919 + 1, device, "hard",
                         defect_free=args.defect_free)
    test = rg.make_scene(args.n_test, args.size, 777_777 + args.seed, device, "hard",
                         defect_free=args.defect_free)
    labels = (test[2].flatten(1).sum(dim=1) > 0).cpu().numpy()

    models = {}
    for mode in ("fusion", "optical", "sonar"):
        torch.manual_seed(args.seed)
        model = rg.PairedNet(args.width).to(device)
        rg.finetune(model, pool, device=device, n_labels=args.labels, steps=args.steps,
                    batch=args.batch, lr=args.lr, seed=args.seed, mode=mode)
        models[mode] = model
        print(f"trained {mode}")

    confidence = scene_scores(models["fusion"], test, "fusion")
    disagree = scene_agreement(models["optical"], models["sonar"], test)

    def rank(x: np.ndarray) -> np.ndarray:
        return np.argsort(np.argsort(x)) / max(len(x) - 1, 1)

    combined = 0.5 * rank(confidence) + 0.5 * rank(disagree)

    rows = []
    for name, score in (("confidence", confidence), ("disagreement", disagree), ("combined", combined)):
        curve = selective_curve(score, labels, COVERAGES)
        for cov, missed in curve.items():
            rows.append({"score": name, "coverage": cov, "missed": missed})
        print(f"{name:13s} " + "  ".join(f"{c:.1f}:{m:.3f}" for c, m in curve.items()))

    with open(os.path.join(args.out, "selective.csv"), "w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=["score", "coverage", "missed"])
        writer.writeheader()
        writer.writerows(rows)

    lines = [r"\begin{table}[htbp]", r"\centering",
             r"\caption{Missed-damage rate among cleared scenes at matched coverage, for three"
             r" deferral scores on held-out rendered scenes. A score is useful only if it beats"
             r" the fused model's own confidence.}", r"\label{tab:disagreement}", r"\small",
             r"\begin{tabular}{l" + "c" * len(COVERAGES) + "}", r"\toprule",
             r"\textbf{Deferral score} & " + " & ".join(f"\\textbf{{{int(100 * c)}}}\\%" for c in COVERAGES) + r" \\",
             r"\midrule"]
    for name in ("confidence", "disagreement", "combined"):
        cells = []
        for cov in COVERAGES:
            row = next(r for r in rows if r["score"] == name and r["coverage"] == cov)
            cells.append(f"{row['missed']:.3f}")
        lines.append(name + " & " + " & ".join(cells) + r" \\")
    lines += [r"\bottomrule", r"\end{tabular}", r"\end{table}"]
    with open(os.path.join(args.out, "table.tex"), "w") as handle:
        handle.write("\n".join(lines) + "\n")

    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        fig, ax = plt.subplots(figsize=(4.4, 3.0))
        for name in ("confidence", "disagreement", "combined"):
            xs = [r["coverage"] for r in rows if r["score"] == name]
            ys = [r["missed"] for r in rows if r["score"] == name]
            ax.plot(xs, ys, marker="o", label=name)
        ax.set_xlabel("coverage (share of scenes cleared)")
        ax.set_ylabel("missed-damage rate among cleared")
        ax.legend(fontsize=7)
        fig.tight_layout()
        fig.savefig(os.path.join(args.out, "curve.png"), dpi=160)
    except Exception as exc:
        print(f"(plot skipped: {exc})")

    print(f"\nwrote {args.out}/selective.csv, table.tex; wall {time.time() - started:.0f} s")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
