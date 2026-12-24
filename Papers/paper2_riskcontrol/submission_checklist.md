# Submission checklist — Paper 2

Target: *Reliability Engineering & System Safety* (Elsevier, elsarticle class, already set).

## What is ready

| item | state |
|---|---|
| `main.tex` / `main.pdf` | 5 pp, elsarticle 5p two-column, builds with no undefined references and no placeholders |
| Abstract | states the decision, the guarantee, the boundary result, and the calibration cost |
| Highlights | four bullets, within the journal's 85-character limit |
| Figures | none yet: the paper is currently table-only |
| Tables | calibration sample size, annotation budget, label-mechanism shift, shift-detector operating characteristic, detector-to-certificate |
| Limitations | written, and states that validation is on synthetic and rendered data, not field captures |
| Conclusion | written |
| Data and code availability | written, pointing at the released repository |

## Before sending

1. **Author details.** `\author`, `\affiliation`, `\ead` still carry placeholders
   (`mhs@example.edu`, `Department of \ldots`). Only the author can fill these.
2. **Figures.** Three are worth adding from stored artefacts, and each is a small job
   because the numbers already exist: (a) coverage against calibration sample size at the
   five per cent target, (b) realised missed rate against the target for plain, weighted and
   recalibrated rules, (c) the shift detector's true- and false-positive rates against bin
   count. A paper of this length is expected to have one or two.
3. **References.** The bibliography now carries the five works the text actually cites
   (selective prediction, evidential uncertainty, conformal prediction, conformal risk
   control, and conformal prediction beyond exchangeability, the last verified by Crossref
   with volume and pages). The three application areas the introduction contrasts itself with
   are described by field rather than by author, which is honest but thin: a reviewer will
   expect one citation each for conformal segmentation on industrial defects, selective
   conformal risk control, and fault-aware selective prediction in structural monitoring.
   Those three need to be found and added by hand, with metadata checked, before submission.
4. **Suggested reviewers** are requested by the journal at submission: pick people from the
   conformal prediction and structural-health-monitoring communities, none from the same
   institution.
5. **Cover letter** is in this folder; fill the placeholders.

## What is deliberately not claimed

Field validation. The paper says where its evidence comes from in the abstract, in
Section "The detector whose scores are certified", and in Limitations. If a reviewer asks for
field data the honest answer is that the companion paper carries the field protocol and this
one carries the guarantee.
