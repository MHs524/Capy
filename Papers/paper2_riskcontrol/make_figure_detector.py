"""Third figure for Paper 2: the shift detector's operating characteristic.

Numbers are the ones reported in the text: eight seeds per regime, 1,200 regions
per sample, mechanism flag fire rate at two bin widths.

    python Papers/paper2_riskcontrol/make_figure_detector.py
"""

from __future__ import annotations

import os

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))

REGIMES = ["no shift", "covariate shift only", "covariate + mechanism"]
FOUR_BINS = [0 / 8, 1 / 8, 8 / 8]
EIGHT_BINS = [0 / 8, 0 / 8, 0 / 8]
SEEDS = 8


def main() -> None:
    x = np.arange(len(REGIMES))
    width = 0.36
    fig, ax = plt.subplots(figsize=(4.4, 2.6))
    b1 = ax.bar(x - width / 2, FOUR_BINS, width, label="4 bins", color="#1f4e79")
    b2 = ax.bar(x + width / 2, EIGHT_BINS, width, label="8 bins", color="#8fa8c8")
    for bars in (b1, b2):
        for bar, v in zip(bars, [b.get_height() for b in bars]):
            ax.annotate(f"{int(round(v * SEEDS))}/{SEEDS}", (bar.get_x() + bar.get_width() / 2, v),
                        textcoords="offset points", xytext=(0, 2), ha="center", fontsize=6)
    ax.set_xticks(x)
    ax.set_xticklabels(REGIMES, fontsize=7)
    ax.set_ylabel("mechanism flag fired", fontsize=8)
    ax.set_ylim(0, 1.1)
    ax.tick_params(labelsize=7)
    ax.legend(fontsize=7, loc="upper left")
    fig.tight_layout()
    out = os.path.join(HERE, "detector_oc.pdf")
    fig.savefig(out, dpi=200)
    fig.savefig(out.replace(".pdf", ".png"), dpi=200)
    print("wrote", out)


if __name__ == "__main__":
    main()
