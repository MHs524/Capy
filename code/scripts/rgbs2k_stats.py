"""What the real paired data actually looks like.

Reads the RGBS2K subset and reports the quantities the thesis assumes from its
renderer: how well the two modalities' annotations agree for the same object, how
speckled the acoustic image is, and how much of a frame the object occupies.

    python code/scripts/rgbs2k_stats.py --root data/raw/rgbs2k_subset
"""

from __future__ import annotations

import argparse
import csv
import glob
import json
import os

import numpy as np
from PIL import Image


def mask_iou(a: np.ndarray, b: np.ndarray) -> float:
    inter = np.logical_and(a, b).sum()
    union = np.logical_or(a, b).sum()
    return 1.0 if union == 0 else float(inter / union)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", default="data/raw/rgbs2k_subset")
    ap.add_argument("--out", default="data/raw/rgbs2k_subset/stats.json")
    args = ap.parse_args()

    stems = sorted(
        os.path.basename(p).rsplit("_", 1)[0]
        for p in glob.glob(os.path.join(args.root, "RGB", "Imgs", "*.png"))
    )
    rows = []
    for stem in stems:
        rgb_mask = np.array(Image.open(os.path.join(args.root, "RGB", "Msks", f"{stem}_RGB.tiff"))) > 0
        snr_mask = np.array(Image.open(os.path.join(args.root, "SNR", "Msks", f"{stem}_SNR.tiff"))) > 0
        sonar = np.array(Image.open(os.path.join(args.root, "SNR", "Imgs", f"{stem}_SNR.pgm"))).astype(np.float32)
        rgb = np.array(Image.open(os.path.join(args.root, "RGB", "Imgs", f"{stem}_RGB.png"))).astype(np.float32)

        h, w = min(rgb_mask.shape[0], snr_mask.shape[0]), min(rgb_mask.shape[1], snr_mask.shape[1])
        a = rgb_mask[:h, :w]
        b = snr_mask[:h, :w]

        background = sonar[~snr_mask]
        rows.append({
            "stem": stem,
            "rgb_mask_frac": float(rgb_mask.mean()),
            "snr_mask_frac": float(snr_mask.mean()),
            "mask_iou": mask_iou(a, b),
            "snr_background_cv": float(background.std() / max(background.mean(), 1e-6)),
            "snr_dynamic_range": float(sonar.max() / max(np.percentile(sonar, 10), 1e-6)),
            "rgb_mean": float(rgb.mean()),
            "rgb_background_cv": float(rgb[~rgb_mask].std() / max(rgb[~rgb_mask].mean(), 1e-6)),
        })
        print(f"{stem}: mask IoU {rows[-1]['mask_iou']:.3f}, "
              f"sonar bg CV {rows[-1]['snr_background_cv']:.2f}, "
              f"object area {100 * rows[-1]['rgb_mask_frac']:.1f}% / {100 * rows[-1]['snr_mask_frac']:.1f}%")

    with open(os.path.join(args.root, "pair_stats.csv"), "w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)

    local = []
    for stem in stems:
        snr = np.array(Image.open(os.path.join(args.root, "SNR", "Imgs", f"{stem}_SNR.pgm"))).astype(np.float64)
        m = np.array(Image.open(os.path.join(args.root, "SNR", "Msks", f"{stem}_SNR.tiff"))) > 0
        h, w = snr.shape
        k = 32
        for y in range(0, h - k, k):
            for x in range(0, w - k, k):
                block = snr[y:y + k, x:x + k]
                if m[y:y + k, x:x + k].any() or block.mean() < 100:
                    continue
                local.append(block.std() / max(block.mean(), 1e-6))
    local = np.array(local)

    ious = np.array([r["mask_iou"] for r in rows])
    summary = {
        "n_pairs": len(rows),
        "mask_iou_median": float(np.median(ious)),
        "mask_iou_mean": float(ious.mean()),
        "pairs_with_no_overlap": int((ious == 0).sum()),
        "snr_background_cv_median_global": float(np.median([r["snr_background_cv"] for r in rows])),
        "snr_background_cv_median_local": float(np.median(local)),
        "snr_implied_looks_local": float(1.0 / np.median(local) ** 2),
        "local_windows": int(len(local)),
        "rgb_background_cv_median": float(np.median([r["rgb_background_cv"] for r in rows])),
        "rgb_object_area_median": float(np.median([r["rgb_mask_frac"] for r in rows])),
        "snr_object_area_median": float(np.median([r["snr_mask_frac"] for r in rows])),
    }
    with open(args.out, "w") as handle:
        json.dump(summary, handle, indent=2)
    print("\n" + json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
