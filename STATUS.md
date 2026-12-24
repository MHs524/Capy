# Programme status — paused pending a GPU

Saved 19 December 2026, at the request of the author, so that work can resume after
the hardware question is settled. Nothing in this repository runs on its own; there
are no automations, watchers or scheduled jobs. The state below is durable.

## Where everything is

```
D:\MHS\Private\St\irq\PhD\Theses\Underwater Inspection with Multimodal Imagery
  git remote: https://github.com/MHs524/Capy   branch: main   17 commits
```

Verify the workspace in three commands:

```sh
bash build.sh          # builds every document; thesis should report 56 pages
cd code && python -m pytest    # 71 tests should pass
git status --short            # should print nothing
```

## What is done

| Artefact | State |
|---|---|
| `Research Plan/plan.pdf` | 18 pp: scope decision, competitor audit, titles, dataset matrix, method stack, chapter budget, publication gates |
| `Thesis Skeleton/main.pdf` | 63 pp; 8 of 10 chapters drafted, 3 appendices; Chapter 5 carries a measured result, a withdrawn claim and the two experiments that test the explanations for it |
| `Papers/paper2_riskcontrol/main.pdf` | 5 pp draft with three measured tables; submitted first by design |
| `Papers/paper1_crossmodal/main.pdf` | 2 pp skeleton; method depends on the renderer |
| `code/mhs/decisions/` | three-way rule, certified missed rate, covariate-weighted variant, shift detector |
| `code/mhs/render/` | water-column forward model and the plausibility gate for rendered pairs |
| `code/mhs/models/` | masked modality objective, differentiable, with the per-sample masking rationale |
| `code/mhs/eval/` | leak-proof splits, defect-level metrics, cluster bootstrap, LaTeX table writer |
| `code/mhs/data/` | Cohen's kappa, nominal Krippendorff alpha, corpus register and audit |
| `Field Pack/` | capture protocol, sheet templates and a checker that rejects an unrecoverable omission |
| `gpu_run/run_gpu3.py` | the rendering study: four arms, four label budgets, three seeds, single file, no data |
| `.capy/setup.json` | TeX Live initialize/refresh **written but never executed**; blocked, see below |

## The findings that must not be lost

**Calibration sample size, not multiplicity, is the binding cost of the certificate.**
At a 5 percent target with delta 0.1: 1,000 and 2,000 labelled regions certify nothing;
5,000 buys 19.5 percent coverage at a realised 3.0 percent; 10,000 buys 25.6 percent at
3.5 percent; 20,000 buys 30.1 percent at 4.3 percent. Annotation budget is a design
variable of the same rank as the architecture.

**The shift detector is characterised, not exact.** At 1,200 regions and four covariate
bins it finds the mechanism change in 8 of 8 seeds and raises one false positive in 8 when
only the covariate moved; at eight bins the false positive vanishes and so does the power.
Residualising the covariate continuously instead of binning is worse (one false alarm with
no shift, two under covariate-only shift), because the deployment sample clusters where
calibration is sparse. Bin width is therefore a tuned parameter with a measured operating
characteristic.

**Covariate reweighting does not survive a change in the score–label mechanism.**
Weighting corrects the estimate of a shifted risk (0.078 against a truth of 0.075,
where the plain estimate stays at 0.085). But when turbidity degrades the defect signal
while intact surface is unchanged, both the plain and the weighted rule clear most of
the surface and miss over a third of its defects against a 5 percent target — the
weighted rule marginally worse. This is the thesis's central negative result and the
reason Chapter 6 pairs risk control with a shift detector.

**The first label-efficiency benchmark was void, and the run that produced it shows why.**
The full 3.35-hour CPU run at the default settings (64 px, budgets 8/32/128/512, 3 seeds,
400 pretrain and 300 fine-tune steps) returned IoU 0.998--1.000 in all 24 cells with zero
missed damage. The entire span from 8 to 512 labels is 0.0015 IoU, smaller than the seed
standard error of any real localisation task. The cause is structural: in that generator
the acoustic image was an algebraic function of the label
(0.65 rim + 0.18 mask - 0.25 shadow), so the label is invertible from the input and the
Bayes error is zero. Eight labelled scenes reaching 0.998 on 128 unseen scenes is the
proof -- no localisation model generalises that far, it can only be reading the label back
off the image. A benchmark whose label is a deterministic function of the imagery cannot
measure label efficiency, whatever the model or the seed count.

**Replacement, and the state of the evidence.** `gpu_run/run_gpu3.py` removes the
invertibility: defect visibility is Bernoulli(0.75) per modality, marine fouling appears
optically only, weld echoes acoustically only, defect contrast is depth-attenuated to
about 0.02 at 3 m, radii run down to one pixel, and the acoustic image is misregistered by
up to 2 px. Verified at 1 seed, 48 px, 150 fine-tune steps: fusion from scratch reaches
IoU 0.31 at 8 labels and 0.29 at 128 against a ceiling of 1.0, so headroom is back and the
single-modality arms are now falsifiable controls. No label-efficiency conclusion exists
yet; that needs the full run at three seeds. Unweighted BCE over about 1 percent defect
pixels collapses to all-background within 60 steps, so the class-balanced loss is part of
the method, and `pred_pos` is reported so a collapse cannot pass as a result.

**The rendering gate returned a split verdict, and it is now the chapter's argument.**
Full run at the default settings (64 px, 3 seeds, 400 pretrain + 300 fine-tune steps,
four arms, 4.2 h on four CPU threads), per-scene IoU on 128 held-out scenes:

| arms | 8 | 32 | 128 | 512 |
|---|---|---|---|---|
| optical + acoustic, supervised | 0.270 | 0.413 | 0.441 | 0.454 |
| optical + acoustic, pretrained | 0.252 | 0.409 | 0.401 | 0.434 |
| optical only | 0.275 | 0.355 | 0.415 | 0.412 |
| acoustic only | 0.168 | 0.277 | 0.281 | 0.267 |

Fusion beats the better single modality by 0.058 +- 0.010 at 32 pairs, 0.026 +- 0.008 at
128 and 0.042 +- 0.006 at 512 (paired over seeds); at eight pairs the advantage vanishes
(0.270 against 0.275 optically). In the currency of the decision layer the gap is much
sharper: at 128 pairs fusion misses 7.6 per cent of defects against 23.7 optically and
19.8 acoustically, recall at 0.3 overlap 0.904 against 0.714 and 0.789. Pretraining loses:
paired over seeds it is 0.018 +- 0.021 behind at 8 pairs, 0.004 +- 0.003 at 32,
0.040 +- 0.011 at 128 and 0.020 +- 0.011 at 512, negative in all three seeds at both
larger budgets. The claim that masked cross-modal pretraining reduces the label budget is
therefore withdrawn for these budgets, and the thesis now argues that the second modality
earns its cost through agreement between modalities rather than through self-supervision.
Two discriminating experiments are pre-registered in Appendix C: a clutter-free
pretraining target, and a low-learning-rate fine-tune that does not overwrite the
initialisation.

**Reproducibility has a floor of about 0.01 IoU, and that is measured, not assumed.**
The same seed produced twice --- once inside a three-seed run, once as a one-seed slice ---
differs by up to 0.006 IoU (six of six arms). Seeds are deterministic in the index, so the
data and initialisation repeat; the arithmetic does not, because CPU reductions do not
associate identically between runs. No claim in this thesis rests on a difference below
0.01 IoU, and the recorded effect sizes are four to ten times that floor.

**The ten-seed replication overturned the three-seed result, and that is now the finding.**
Per-scene IoU at 128 labelled pairs, paired per seed, ten seeds: fusion supervised
0.432 +- 0.012 against optical only 0.366 +- 0.021, a paired difference of +0.067 +- 0.021,
positive in eight of ten seeds; missed damage 0.070 against 0.224 (a factor of 3.2) with
non-overlapping ten-seed ranges [0.055, 0.086] and [0.156, 0.258]. Pretraining does nothing
measurable: -0.003 +- 0.012 with the clutter-laden target and +0.005 +- 0.014 with a clean
one. The earlier three-seed deficit of -0.040 +- 0.011, negative in every seed, did not
replicate, and neither did the two effects attached to explaining it (lower learning rate,
clean target). The pretraining claim is withdrawn as not established rather than as refuted;
the fusion result replaces it as the contribution. Resolution, measured: per-seed sd 0.04 for
the pretraining difference and 0.066 for fusion-versus-optics, so 0.03 needs about 14 and 38
seeds respectively, and three seeds resolve only ~0.07.

**The real paired corpus was measured: pairing is temporal, and the renderer's speckle is
right.** Sixty pairs of RGBS2K (fetched by ranged requests; the 10.4 GB archive is not
downloadable at 140 kB/s here). The optical and acoustic annotations of the same object have
median IoU 0.00 and do not intersect in 50 of 60 pairs, so pairing is temporal and not
spatial; the annotated object covers a median 0.57 per cent of the optical frame and 0.21 per
cent of the acoustic one. Speckle: the global background coefficient of variation is 2.1,
which looks like under one look and would mean the renderer is far too optimistic --- but that
statistic is dominated by range falloff and sector structure. Over 32x32 windows the median
is 0.559 (IQR 0.47-0.72), i.e. 3.2 looks, matching the renderer's four-look model, and the
optical background gives 0.51 against 0.50 rendered. The estimator has to be local; the first
version of this finding was wrong and is corrected in the chapter.

**Disagreement between modalities is a worse abstention score than the model's own
confidence.** At matched coverage on held-out rendered scenes: confidence misses 0.113 at
50 per cent coverage, disagreement 0.316; at 80 per cent, 0.247 against 0.355; the rank
combination is worse than confidence alone. The candidate method-level novelty died here,
before it was proposed as one, and the script is kept so nobody re-derives it.

**The real-data arm says the acoustic branch hurts without registration.** 256 RGBS2K pairs
(179 train, 77 test), 128 px, three seeds, optical mask as the label: optical-only per-scene
IoU 0.486 against 0.438 fused, a paired difference of -0.048 +- 0.012, negative in all three
seeds. On the registered synthetic benchmark the same comparison gives +0.067 and 3.2 times
fewer missed defects. The disagreement between the two is the paper's condition: fusion pays
when the views observe the same surface, and the public corpus pairs them temporally only
(mask IoU 0.00). An earlier run appeared to show fusion helping (+0.001, +0.028, +0.066), but
the three runs had different test-set sizes while the download was filling; on a fixed split
the sign reverses.

## What is blocked, and on what

| Blocker | Blocks | Unblocking action |
|---|---|---|
| No GPU (local card is an MX350, 2 GB; `torch` is CPU-only) | Ch. 5, Paper 1, Ch. 8, 40 of the missing 82 pages | Buy a used 3090-class card, rent 24 GB hours, or obtain a university allocation |
| No site access yet | the field arm of Paper 2 and the transfer claim | One structure, two visits, colour chart, scale bar, certified defect survey — the capture pack for it is ready |
| `mhs524/capy` not in the UNDE project catalog | the TeX Live snapshot build and activation | Add the repo to the project; if absent from the picker, grant the Capy GitHub App access to that private repository |

## Hardware requirement, concretely

The pipeline needs 16–24 GB of VRAM: parameterised 3D Gaussian splatting for the render,
plus adapter tuning of a frozen visual backbone and repeated sweeps for label-efficiency
curves. A 24 GB card runs every experiment in Paper 1; 12 GB runs them at reduced
resolution with more wall-clock time. A 2 GB card runs none of them.

Rough guide: rented 3090/A5000-class hours cost a few dollars each and a full Paper 1
sweep is tens of hours; a used 3090 is a one-off purchase that removes the constraint
permanently. Cloud credits on this organisation's Capy account are exhausted, so
cloud machines are not currently an option through Capy.

## Resume in this order

1. ~~**Field capture pack.**~~ **Done** — `Field Pack/field_pack.pdf`, with `captures_template.csv`,
   `defects_template.csv` and a checker (`code/scripts/check_capture_sheet.py`).
2. **Rendering pipeline.** *Forward model and plausibility gate are done and tested*
   (`code/mhs/render/`). What remains is the acoustic branch and the learned decoder
   around them, then the GPU runs.
3. **Chapter 5** (representation) and **Paper 1** experiments. Needs the pipeline.
4. **Chapter 8** (experiments) and the field validation. Needs results and the site.
5. **Thesis integration**, trimming to 120 pages, and the two submission gates.

## Page budget, so the target stays honest

Body is 38 pages of 120. The gap is 40 pages of experiment tables and 42 pages of
expansion in chapters that exist. If the defence came before the experiments the thesis
would be about 70 pages, and prose cannot substitute for tables with numbers in them.

## What not to do

Do not draft chapters to move the page count, and do not report a bound without the
conditions attached to it. Both are the failure modes this programme was designed to
avoid, and Chapter 9 names them as threats to validity.
