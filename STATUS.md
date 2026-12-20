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
| `Thesis Skeleton/main.pdf` | 56 pp; 8 of 10 chapters drafted, 3 appendices; compiles with no overfull boxes |
| `Papers/paper2_riskcontrol/main.pdf` | 5 pp draft with three measured tables; submitted first by design |
| `Papers/paper1_crossmodal/main.pdf` | 2 pp skeleton; method depends on the renderer |
| `code/mhs/decisions/` | three-way rule, certified missed rate, covariate-weighted variant, shift detector |
| `code/mhs/render/` | water-column forward model and the plausibility gate for rendered pairs |
| `code/mhs/models/` | masked modality objective, differentiable, with the per-sample masking rationale |
| `code/mhs/eval/` | leak-proof splits, defect-level metrics, cluster bootstrap, LaTeX table writer |
| `code/mhs/data/` | Cohen's kappa, nominal Krippendorff alpha, corpus register and audit |
| `Field Pack/` | capture protocol, sheet templates and a checker that rejects an unrecoverable omission |
| `.capy/setup.json` | TeX Live initialize/refresh **written but never executed**; blocked, see below |

## The two findings that must not be lost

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
