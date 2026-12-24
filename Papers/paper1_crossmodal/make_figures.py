"""Figures for Paper 1, drawn from the stored per-seed results.

Panel (a): per-scene IoU against label budget for the three modality arms, three
seeds, from gpu_run/hard/results.csv.
Panel (b): the ten-seed comparison at 128 labelled pairs, fusion against optics
alone, with the per-seed values shown.

    python Papers/paper1_crossmodal/make_figures.py
"""

from __future__ import annotations

import csv
import glob
import math
import os

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
GPU = os.path.join(ROOT, "gpu_run")


def read(path):
    with open(path) as handle:
        return list(csv.DictReader(handle))


def main() -> None:
    hard = read(os.path.join(GPU, "hard", "results.csv"))
    budgets = sorted({int(r["labels"]) for r in hard})
    arms = [("fusion", "scratch", "optical + acoustic"), ("optical", "scratch", "optical only"),
            ("sonar", "scratch", "acoustic only")]

    fig, axes = plt.subplots(1, 2, figsize=(7.0, 2.7))

    ax = axes[0]
    for mode, method, label in arms:
        means, ses = [], []
        for b in budgets:
            vals = [float(r["iou_scene"]) for r in hard
                    if r["mode"] == mode and r["method"] == method and int(r["labels"]) == b]
            means.append(np.mean(vals))
            ses.append(np.std(vals, ddof=1) / math.sqrt(len(vals)) if len(vals) > 1 else 0.0)
        ax.errorbar(budgets, means, yerr=ses, marker="o", capsize=2, label=label, linewidth=1.2)
    ax.set_xscale("log")
    ax.set_xlabel("labelled pairs", fontsize=8)
    ax.set_ylabel("per-scene IoU, held out", fontsize=8)
    ax.set_title("(a) label efficiency, three seeds", fontsize=8)
    ax.tick_params(labelsize=7)
    ax.legend(fontsize=6)

    ax = axes[1]
    def collect(prefix, method):
        vals = []
        for f in sorted(glob.glob(os.path.join(GPU, prefix, "results.csv"))):
            for r in read(f):
                if r["method"] == method:
                    vals.append(float(r["iou_scene"]))
        return np.array(vals)

    fusion = collect("same_s*", "scratch")
    optical = collect("opt_s*", "scratch")
    diff = fusion[: len(optical)] - optical[: len(fusion)]
    se = diff.std(ddof=1) / math.sqrt(len(diff))

    ax.bar([0, 1], [fusion.mean(), optical.mean()], color=["#1f4e79", "#8fa8c8"], width=0.55)
    ax.errorbar([0, 1], [fusion.mean(), optical.mean()],
                yerr=[fusion.std(ddof=1) / math.sqrt(len(fusion)),
                      optical.std(ddof=1) / math.sqrt(len(optical))],
                fmt="none", ecolor="black", capsize=3)
    for x, vals in ((0, fusion), (1, optical)):
        ax.scatter(np.full(len(vals), x) + np.random.default_rng(0).normal(0, 0.04, len(vals)),
                   vals, s=8, color="black", alpha=0.6)
    ax.set_xticks([0, 1])
    ax.set_xticklabels(["optical +\nacoustic", "optical\nonly"], fontsize=7)
    ax.set_ylabel("per-scene IoU, 128 pairs", fontsize=8)
    ax.set_title(f"(b) ten seeds, difference {diff.mean():+.3f} $\\pm$ {se:.3f}", fontsize=8)
    ax.tick_params(labelsize=7)

    fig.tight_layout()
    out = os.path.join(HERE, "label_efficiency.pdf")
    fig.savefig(out, dpi=200)
    fig.savefig(out.replace(".pdf", ".png"), dpi=200)
    print("wrote", out)


if __name__ == "__main__":
    main()
