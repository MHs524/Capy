# Research code

Paper 2 comes first in this programme, and this package starts where its risk is
concentrated: the decision layer. A wrong bound invalidates every experiment
built on it, and unlike a training run its correctness can be established on a
CPU in seconds.

```
mhs/decisions/risk_control.py   three-way decisions with a certified missed-damage rate
mhs/decisions/shift.py          two-tier shift detection: covariate versus mechanism
mhs/metrics/calibration.py      ECE, reliability curves, Brier score
mhs/eval/splits.py              site-, sensor- and visibility-held-out splits that cannot leak
mhs/eval/metrics.py             defect-level metrics and the three-way Pareto front
mhs/eval/aggregate.py           cluster bootstrap over structures, not over regions
mhs/eval/report.py              LaTeX tables generated from artefacts, escaped
mhs/data/agreement.py           Cohen's kappa and nominal Krippendorff alpha, per stratum
mhs/data/capture.py             field capture-sheet validation
mhs/render/medium.py            the water column as a pure forward model
mhs/render/validity.py          the plausibility gate for rendered pairs
mhs/models/mmm.py               masked modality objective, numpy and torch
scripts/annotation_report.py    agreement report from a labelling CSV, with --latex
data/manifest.json              the corpus register, with what still needs auditing
scripts/audit_datasets.py       prints that register and the open items
tests/                          68 tests, all CPU, all deterministic
```

```sh
python -m pytest                 # from this directory
python scripts/audit_datasets.py # from this directory
```

## What the tests pin down

Two results here are worth more than the code.

First, the certificate is conservative for a reason that belongs in the paper:
bounding a conditional missed-damage rate simultaneously over 400 candidate
thresholds at delta = 0.1 costs about half of the achievable coverage, so a
thousand calibration regions buy roughly one tolerated miss per thirty cleared
regions at five percent, not one per twenty. The thesis therefore reports the
calibration-set size each operating point needs instead of assuming it.

Second, and this one corrects an assumption of the proposal: reweighting the
calibration set by a measurable acquisition covariate does **not** rescue the
bound when turbidity changes the relationship between score and label rather than
the distribution of the covariate. `test_weighting_cannot_repair_a_change_in_the_label_mechanism`
holds that failure in place at a 5 percent target against an observed rate above
20 percent, so it cannot be quietly forgotten. Risk control needs a shift
detector and test-time recalibration beside it; weighting alone is not enough.
