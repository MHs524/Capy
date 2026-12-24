# Outstanding items

Everything in this repository that is still a placeholder, an unverified claim, or a decision
waiting on the author. Generated 24 December 2026. Nothing here is a plan; the plan is in
`STATUS.md`.

Each item says **where** it is, **what** is missing, and **who** can close it. "Author" means
only you; "Code" means I can close it from the repository.

---

## 1. Your identity in the papers (blocks both submissions)

| file | line | currently | needs |
|---|---|---|---|
| `Papers/paper1_crossmodal/main.tex` | 27 | `\author[mhs]{M. H. S.}` | full name as it appears on the journal record |
| `Papers/paper1_crossmodal/main.tex` | 28 | `\ead{mhs@example.edu}` | working email |
| `Papers/paper1_crossmodal/main.tex` | 30 | `organization={Department of \ldots, University of \ldots}` | department and university |
| `Papers/paper2_riskcontrol/main.tex` | 30 | `\author[mhs]{M. H. S.}` | same |
| `Papers/paper2_riskcontrol/main.tex` | 31 | `\ead{mhs@example.edu}` | same |
| `Papers/paper2_riskcontrol/main.tex` | 33 | `organization={Department of \ldots, University of \ldots}` | same |
| `Papers/paper2_riskcontrol/cover_letter.md` | 41 | `M. H. S.`, `Department of [ ]`, `[email]` | same |
| `Thesis Skeleton/main.tex` | 5 | `\thesisauthor{M. H. S.}` | name as it appears on the degree record |

No other file contains a placeholder. Both papers also need `country={Iran}` confirmed and,
if the journal requires it, an ORCID.

## 2. Paper 2 — what remains before submission

Blocked on the author block above. Then:

1. **Submission portal**: journal, article type, suggested reviewers (three to five, from
   conformal prediction and structural health monitoring, none at your institution).
2. **Highlights**: four bullets are in the manuscript; the portal wants them as a separate
   file and each under 85 characters — check the character count when pasting.
3. **One more figure is worth adding** (Code): the shift detector's true- and false-positive
   rates against bin count. The numbers are already in the text and in `code/`; the figure is
   a small script like `make_figures.py`. Optional but it is the one panel a reviewer will
   look for, because the operating characteristic is the paper's honest answer to "does the
   detector work?".
4. **`Papers/paper2_riskcontrol/submission_checklist.md`** lists these in the same order the
   portal asks for them.

## 3. Paper 1 — one decision, then submission

1. **Decision (Author)**: submit now as it stands, or wait for more real data. My
   recommendation is submit: the paper carries a complete rendered-benchmark result, the
   pretraining negative with its replication, the corpus audit, and the real-data arm that
   bounds both. Waiting for the full 1,971-pair corpus would strengthen one table and delay
   the submission cycle.
2. **Author block** — see §1.
3. **Figures (Code)**: Paper 1 has no figures yet. The label-efficiency curve exists in
   `gpu_run/hard/curve.png` and the per-seed data in `gpu_run/*_s*/results.csv`, so a
   two-panel figure (label efficiency with the ten-seed error bars; fusion against optics at
   matched coverage) is a script, not new work.
4. **Real-data arm sample size**: the arm uses 256 of RGBS2K's 1,971 pairs (179 train / 77
   test). Fetching more is a matter of time on this link, not a technical obstacle —
   `code/scripts/fetch_rgbs2k_subset.py --pairs 600`.

## 4. Thesis — 68 of 120 pages

The body is complete in structure (10 chapters, 3 appendices) and every claim in it is either
measured or marked unmeasured. What is short is measured content:

| chapter | pages now | missing | who |
|---|---|---|---|
| 7 — risk-annotated asset models | 4 | **the whole measurement**; needs a decision on whether a simulated asset inventory is acceptable evidence | Author decides, then Code |
| 8 — experiments | 6 | field validation, edge deployment, inspector study, geometry results — all specified, none run | field data (Author) |
| 6 — decision | 8 | the field arm; everything else measured on synthetic score distributions and a trained detector | field data (Author) |
| 4 — data | 8 | datasheet rows for corpora whose licences are still unread (§5) | Code can verify |
| 9–10 — discussion, conclusion | 4 | can grow once Ch 7 exists | Code |

**The arithmetic**: 120 pages needs about 52 more, and all of them have to come from Chapters
7 and 8. No prose expansion should be substituted for measurement.

**Front matter**: `Thesis Skeleton/front/declaration.tex` says that Chapters 5 and 6 draw on
two journal articles and that "the extent of the overlap, and the contributions of
co-authors, are stated at the head of each chapter". No chapter currently carries such a
statement — either add one to Chapters 5 and 6 (Author, since it is a statement about
authorship) or remove the sentence from the declaration. Left as it is, the declaration
points at something that is not there.

## 5. Data and licences

| corpus | state | what to do |
|---|---|---|
| RGBS2K | CC-BY 4.0, verified on Zenodo record 19114162 | 268 pairs downloaded of 1,971; `fetch_rgbs2k_subset.py` resumes |
| RGBS50 | no licence stated, distributed via Baidu | email sent to `cv_heu@163.com` (B. Wang); awaiting reply |
| 12 others | `licence: "verify"` in `code/data/manifest.json` | `python code/scripts/audit_datasets.py` lists them; read each on its own record |

`code/scripts/audit_datasets.py --strict` fails on any corpus whose licence is unread, which
is the current state for 13 of 14. Until a licence is read, the rule in the thesis is that the
corpus is cited by name only: no example images, no derived figures, no released weights.

## 6. Repository mechanics

1. **`data/raw/` is git-ignored** on purpose (licence-bound, large). It holds the RGBS2K
   subset and the fetch logs; it does not travel with the repository.
2. **The project Setup for `mhs524/capy`** is written but never executed: the repo is not in
   the UNDE project catalog, so `environment.applySetup` refuses it. Needs someone with
   project-admin rights to add the repository, or the Capy GitHub App granted access to it.
3. **Tests**: `cd code && python -m pytest` passes 71/71 under the Python 3.9 environment;
   the Python 3.12 interpreter on this machine has no pytest. Install it there
   (`python -m pip install pytest`) if you want to run the suite from that interpreter.
4. **Nothing is running**; no background jobs, no schedulers, no automations.

## 7. Things that are deliberately not claimed

Listed so that no one "completes" them by inventing numbers:

- any field measurement: no structure has been inspected, and no claim rests on one;
- Chapter 7's asset models: simulated at best, and currently not even that;
- the third paper (asset models) mentioned in the plan: unstarted;
- transfer to an unseen structure or sonar unit: specified, not run;
- the "10x" style claims about rendering cost: not measured.

The full list of what was tried and rejected — the invertible benchmark, the pretraining
claim, the disagreement score — is in `STATUS.md`.
