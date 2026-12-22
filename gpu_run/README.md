# Label efficiency: what ran, why the first answer was void, what to run next

One file, no dataset, no network. `run_gpu3.py` renders synthetic optical--acoustic
pairs with the thesis water-column model, pretrains a two-branch network with masked
modality modelling on *unlabelled* pairs, then fine-tunes at several label budgets
against a from-scratch baseline and against single-modality arms.

## The first version saturated, and that is the finding

The full run of `run_gpu.py` / `run_gpu2.py` at default settings (64 px, budgets
8/32/128/512, 3 seeds, 400 pretrain + 300 fine-tune steps, 3.35 h on CPU) wrote:

| method | 8 | 32 | 128 | 512 |
|---|---|---|---|---|
| supervised from scratch | 0.998 ± 0.000 | 0.999 ± 0.000 | 1.000 ± 0.000 | 0.999 ± 0.000 |
| masked pretraining | 0.999 ± 0.000 | 0.999 ± 0.000 | 1.000 ± 0.000 | 1.000 ± 0.000 |

Zero missed damage in all 24 cells. The whole span from 8 to 512 labels is 0.0015 IoU.

That is not a good detector, it is an invertible task. In that generator the acoustic
image was an algebraic function of the label,

    sono = 0.12 + 0.65 * rim(mask) + 0.18 * mask - 0.25 * shadow(mask)

so the label could be read back off the image and the Bayes error was zero. The proof
is not the model's score but its generalisation: **eight labelled scenes reached 0.998
on 128 unseen scenes.** Nothing localises damage that well from eight examples; it was
recovering the generator. A benchmark whose label is a deterministic function of the
imagery cannot measure label efficiency at any seed count.

## What `run_gpu3.py` changes

| | v1 | v2 |
|---|---|---|
| defect visible | both modalities, always | Bernoulli(0.75) per modality, so some defects are invisible in both |
| defect contrast | +0.28 radiance, strong acoustic rim | +0.08 radiance, weak rim, attenuated to ~0.02 at 3 m |
| defect size | 3--8 px radius | 1--6 px radius |
| clutter | none | marine fouling, optical only; weld echoes, acoustic only |
| acoustic alignment | exact | misregistered up to 2 px |
| loss | unweighted BCE + Dice | class-balanced BCE (pos_weight clipped to 20) + Dice |

Now the label is not a function of either image alone: a single-modality model must
call fouling, or weld, damage. The `optical` and `acoustic` arms exist to make the
fusion claim falsifiable rather than decorative.

The balanced loss is not cosmetic. At roughly 1 percent defect pixels the unweighted
loss collapses to all-background within 60 steps — every arm scored IoU 0.000, missed
1.000. `pred_pos` is written to `results.csv` so a collapse cannot pass for a result.

## Run it

```bash
pip install torch numpy            # matplotlib optional, only for curve.png

python run_gpu3.py --out hard                  # the experiment
python run_gpu3.py --out smoke --quick         # pipeline check, about a minute
python run_gpu3.py --out control --scenes easy  # reproduces the v1 saturation
python run_gpu3.py --out hard --device cpu --threads 4   # laptop, ~2-4 h
```

Outputs in `--out`: `results.csv` (one row per mode, method, budget, seed),
`summary.csv` (mean and standard error), `table.tex` (booktabs, thesis-ready),
`curve.png`, `run.json` (config, torch version, device, wall time).

Nothing else is needed: no dataset, no checkpoint, no config file.

## The state of the evidence

Established, at 1 seed / 48 px / 150 fine-tune steps: fusion from scratch reaches
per-scene IoU 0.31 at 8 labels and 0.29 at 128, against a ceiling of 1.0. Headroom
exists, and the ceiling effect is gone.

Not established: anything about pretraining. At 100 pretrain and 150 fine-tune steps
the arms sat inside their own noise (0.279 and 0.282 against 0.314 and 0.292). That is
what too few steps looks like, not a negative result.

## How to read the output

- **Absolute IoU means nothing.** Synthetic scenes, 128-scene test set. What matters is
  the gap between `pretrained` and `scratch` at each budget, and whether it closes as
  labels grow.
- **Report means over ≥5 seeds.** A gap counts only if it exceeds about two standard
  errors; the seed spread on this benchmark is larger than the effect we are hunting.
  Measured resolution: the per-seed s.d. of a paired difference is 0.054 IoU, so this
  design needs ~10 seeds to detect 0.05 and ~26 to detect 0.03.
- **Nothing below ~0.01 IoU is an effect.** Two independent productions of the same seed —
  a one-seed slice and the same seed inside a three-seed run — differ by up to 0.006 IoU,
  because CPU reductions do not associate identically between runs. Seeds are deterministic
  in the index (same data, same initialisation) but the arithmetic is not bit-reproducible.
- **A fusion win must beat both single-modality arms**, not just scratch-fusion. If
  `optical`-only matches fusion, the second modality is not earning its cost.
- **`missed_rate` at 0.1 overlap and `recall_30`** are the quantities the decision
  layer in Chapter 6 consumes; IoU alone does not tell you what the risk certificate
  sees.

## Honest limits

Synthetic scenes cannot reproduce real acoustic clutter, biofouling or hull geometry.
The pretraining task and the target task share a generator, so real data will be
harder on the pretrained branch than this benchmark suggests. One architecture, one
objective, one learning rate: this is a feasibility gate before a field campaign, not
an ablation study.
