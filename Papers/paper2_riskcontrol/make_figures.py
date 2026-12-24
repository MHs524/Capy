"""Figures for Paper 2, from the numbers the calibration studies produced.

Two panels, both measured:

  (a) coverage of the certified clear set against the calibration sample size, at a
      five per cent target. The first two sizes certify nothing, which is the
      recalibration-cost result the paper argues about;
  (b) the realised missed-damage rate under a change in the score--label mechanism,
      plain and covariate-weighted, against the five per cent target they were both
      calibrated to.

    python Papers/paper2_riskcontrol/make_figures.py
"""

from __future__ import annotations

import os

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))

CAL_SIZES = [1_000, 2_000, 5_000, 10_000, 20_000]
COVERAGE = [0.0, 0.0, 0.195, 0.256, 0.301]
REALISED = [None, None, 0.030, 0.035, 0.043]

RULES = ["Plain\ncalibration", "Covariate\nweighted"]
SHIFT_COVERAGE = [0.748, 0.658]
SHIFT_MISSED = [0.372, 0.403]

TARGET = 0.05


def main() -> None:
    fig, axes = plt.subplots(1, 2, figsize=(7.0, 2.7))

    ax = axes[0]
    certified = [(n, c) for n, c in zip(CAL_SIZES, COVERAGE) if c > 0]
    ax.plot([n for n, _ in certified], [c for _, c in certified], "o-", color="#1f4e79")
    for i, (n, c) in enumerate(zip(CAL_SIZES, COVERAGE)):
        if c == 0:
            ax.plot([n], [0.0], "x", color="#a33")
            ax.annotate("no certificate", (n, 0.0), textcoords="offset points",
                        xytext=(14, 9 + 12 * i), ha="center",
                        fontsize=6, color="#a33")
    ax.set_xscale("log")
    ax.set_xlabel("calibration regions")
    ax.set_ylabel("coverage of the certified clear set")
    ax.set_ylim(-0.03, 0.40)
    ax.set_title("(a) calibration cost at a 5 per cent target", fontsize=8)
    ax.tick_params(labelsize=7)

    ax = axes[1]
    bars = ax.bar(RULES, SHIFT_MISSED, color=["#1f4e79", "#8fa8c8"], width=0.55)
    ax.axhline(TARGET, color="#a33", linestyle="--", linewidth=1)
    ax.annotate("certified target 0.05", (1.42, TARGET), textcoords="offset points",
                xytext=(0, 4), ha="right", fontsize=6, color="#a33")
    for bar, miss, cov in zip(bars, SHIFT_MISSED, SHIFT_COVERAGE):
        ax.annotate(f"{miss:.3f}\ncoverage {cov:.2f}", (bar.get_x() + bar.get_width() / 2, miss),
                    textcoords="offset points", xytext=(0, 3), ha="center", fontsize=6)
    ax.set_ylabel("realised missed-damage rate")
    ax.set_ylim(0, 0.50)
    ax.set_title("(b) when water changes the score--label link", fontsize=8)
    ax.tick_params(labelsize=7)

    fig.tight_layout()
    out = os.path.join(HERE, "calibration_cost.pdf")
    fig.savefig(out, dpi=200)
    fig.savefig(out.replace(".pdf", ".png"), dpi=200)
    print("wrote", out)


if __name__ == "__main__":
    main()
