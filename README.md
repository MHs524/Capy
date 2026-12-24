# Doctoral programme files

Read `Research Plan/plan.pdf` first. It records the scope decision, the
competitor audit, the titles, the dataset matrix, the chapter budget and the
publication gates. Everything else here implements it.

```
Research Plan/          plan.tex -> plan.pdf   (18 pp, the plan of record)
Thesis Skeleton/        mhsphd.cls             (the style file, decided)
                        main.tex -> main.pdf   (68 pp, 10 chapters + 3 appendices)
Papers/paper1_crossmodal/    main.tex          (Elsevier 5p, two-column, Paper 1)
Papers/paper2_riskcontrol/   main.tex          (Elsevier 5p, two-column, Paper 2)
Thesis Persian/         main.tex -> main.pdf   (52 pp, SUT template, XeLaTeX + BibTeX)
Talk/                   make_deck.py -> thesis_talk_30min.pptx   (21 slides, speaker notes)
Field Pack/             field_pack.tex -> .pdf   (3 pp to carry to a site)
                        captures_template.csv, defects_template.csv
```

The Persian thesis is the Sahand University of Technology format
(`Sahand_LaTexFormat4PhD/SUT_Thesis_1403.08.09.zip`), compiled with XeLaTeX.
Its `styles/commands.tex` has been pointed at a font installed on this machine
(Tahoma) because the template's own fonts (XB Niloofar, Yas, IranNastaliq,
XB Titre, XM Traffic) are not installed here; swap them back if you install
the font set.

## Build

One command builds every document (MiKTeX is already installed on this machine):

```sh
bash build.sh                # all seven documents
bash build.sh thesis         # plan|thesis|paper1|paper2|seminar|field|persian
bash build.sh persian        # XeLaTeX + bibtex for the Persian thesis
python Talk/make_deck.py     # regenerate the 30-minute talk deck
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

All ten chapters and the three appendices are written. What is measured is in
`STATUS.md`; what is missing, and the exact place it is missing from, is in
`OUTSTANDING.md`.

## What is not here yet

No field data. Chapter 7 (geometry) and Chapter 8's field, edge and inspector
studies are written as protocol and are labelled unmeasured in the text.
`OUTSTANDING.md` is the list of everything a reader would still have to fill
in, and it is kept current.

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
