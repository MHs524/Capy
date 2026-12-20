# Doctoral programme files

Read `Research Plan/plan.pdf` first. It records the scope decision, the
competitor audit, the titles, the dataset matrix, the chapter budget and the
publication gates. Everything else here implements it.

```
Research Plan/          plan.tex -> plan.pdf   (17 pp, the plan of record)
Thesis Skeleton/        mhsphd.cls             (the style file, decided)
                        main.tex -> main.pdf   (29 pp of structure, 10 chapters + 3 appendices)
Papers/paper1_crossmodal/    main.tex          (Elsevier 5p, two-column, Paper 1 skeleton)
Papers/paper2_riskcontrol/   main.tex          (Elsevier 5p, two-column, Paper 2 skeleton)
Field Pack/             field_pack.tex -> .pdf   (3 pp to carry to a site)
                        captures_template.csv, defects_template.csv
```

## Build

Each folder builds on its own; MiKTeX is already installed on this machine.

```sh
cd "Research Plan"      && latexmk -pdf plan.tex
cd "../Thesis Skeleton" && latexmk -pdf main.tex
cd "../Papers/paper1_crossmodal"   && latexmk -pdf main.tex
cd "../Papers/paper2_riskcontrol"  && latexmk -pdf main.tex
```

Both paper folders need two or three `pdflatex` passes plus `bibtex` before
citations resolve:

```sh
pdflatex main && bibtex main && pdflatex main && pdflatex main
```

## Thesis class options

```latex
\documentclass{mhsphd}                     % two-sided, for binding
\documentclass[oneside]{mhsphd}            % review copies
\documentclass[draft]{mhsphd}              % DRAFT watermark, figures skipped
\documentclass[linenumbers]{mhsphd}        % needs \usepackage{lineno} installed
```

Replace the `\ldots` placeholders in `Thesis Skeleton/main.tex`
(author, department, university, supervisor) before the first build you show
anyone.

## Filling order

1. `chapters/04_data.tex` — **written**. Corpus register with its audit column,
   three label tiers, the acquisition covariate record, the transfer splits, the
   tank degradation ladder, the field campaign, benchmark obligations.
2. `chapters/03_related.tex` — **written**. The four communities, the rendering
   line, and the gap table mapping every row to the chapter that closes it.
3. `chapters/06_method_decision.tex` — **written**. The certificate, its cost in
   calibration regions, the boundary of reweighting, the shift detector.
4. `chapters/02_physics.tex` — **written**. Image formation, sonar geometry, defect
   phenomenology, and the two consequences for learning.
5. `chapters/01_introduction.tex` — **written**. Problem, thesis statement, RQs,
   contributions table, scope, structure.
6. `chapters/05_method_representation.tex` — needs the renderer. Not writable
   without a GPU; do not pad it.
7. `chapters/08_experiments.tex` — grows as results arrive; written last.

## What is not here yet

No experiments, no results, no figures, no field data. `\todo{...}` marks every
place that needs a number or a decision. The skeletons are scaffolding, not
drafts, and the plan says so explicitly.

## Related material in this folder

- `Seminar Files/` — the doctoral seminar, 13 chapters. Its Chapter 12 is the
  broad six-work-package agenda that `Research Plan/plan.pdf` supersedes.
  To splice the narrowed programme in, replace
  `\input{chapters/12_agenda}` in `Seminar Files/main.tex` with an `\input` of a
  new chapter file, or leave the seminar as the review of record and cite the
  plan as a separate document.
- `Novitex Suggestions/NovixSuggestion.docx` — the proposal reviewed in
  Chapter 1–2 of the plan.

## code/

Paper 2 is now submitted first (see "Why Paper 2 is submitted first" in the
plan), so the decision layer is where the research code starts: a three-way rule
whose missed-damage rate is certified at a chosen level, with 12 CPU tests.

```
python -m pytest                  # from code/
python code/scripts/audit_datasets.py
```

Three results in there matter more than the code, and one of them corrects an
earlier version of this note.

The binding cost of a certificate is calibration sample size, not the multiplicity
correction: at a 5 percent target nothing certifies with 1,000 or 2,000 labelled
regions, 5,000 buys 19.5 percent coverage at a realised rate of 3.0 percent, and
20,000 buys 30.1 percent at 4.3 percent. Calibration size is therefore a reported
quantity behind every operating point.

Covariate reweighting does what the theory says: at a fixed threshold the plain
estimate sits at 0.085 while the deployment truth is 0.075, and the weighted
estimate lands at 0.078.

And reweighting does not rescue the bound when turbidity changes the
score-label relationship rather than the covariate distribution: at a 5 percent
target both rules clear most of the surface and miss over a third of its defects,
the weighted one slightly worse. A test holds that failure in place, which is why
the plan pairs risk control with shift detection and test-time recalibration.
