#!/usr/bin/env bash
# Build every document in this repository with one command.
#
#   bash build.sh            build everything
#   bash build.sh thesis     build one target: plan|thesis|paper1|paper2|seminar
#
# Uses latexmk when it works (TeX Live on Linux, where texlive-latex-extra
# provides it) and falls back to plain pdflatex/bibtex passes when it does not
# (MiKTeX on Windows ships a latexmk that needs a Perl it may not have). The
# device and a cloud machine therefore produce the same output.
set -euo pipefail
cd "$(dirname "$0")"

target_plan="Research Plan/plan.tex"
target_thesis="Thesis Skeleton/main.tex"
target_paper1="Papers/paper1_crossmodal/main.tex"
target_paper2="Papers/paper2_riskcontrol/main.tex"
target_seminar="Seminar Files/main.tex"
target_field="Field Pack/field_pack.tex"
target_fa="Thesis Persian/main.tex"
fa=0

case "${1:-all}" in
  plan)    docs=("$target_plan") ;;
  thesis)  docs=("$target_thesis") ;;
  paper1)  docs=("$target_paper1") ;;
  paper2)  docs=("$target_paper2") ;;
  seminar) docs=("$target_seminar") ;;
  field)   docs=("$target_field") ;;
  persian) docs=("$target_fa"); fa=1 ;;
  all)     docs=("$target_plan" "$target_thesis" "$target_paper1" "$target_paper2"
                  "$target_seminar" "$target_field" "$target_fa"); fa=1 ;;
  *) echo "usage: bash build.sh [all|plan|thesis|paper1|paper2|seminar|field|persian]" >&2; exit 2 ;;
esac

have_latexmk=0
if command -v latexmk >/dev/null 2>&1 && latexmk -v >/dev/null 2>&1; then
  have_latexmk=1
fi
echo "engine: $([ "$have_latexmk" -eq 1 ] && echo latexmk || echo 'pdflatex passes')"

fail=0
total=0
for doc in "${docs[@]}"; do
  if [ ! -f "$doc" ]; then
    echo "skip (not present): $doc"
    continue
  fi
  dir="$(dirname "$doc")"
  base="$(basename "$doc")"
  stem="${base%.tex}"
  mkdir -p "$dir/build"

  printf '=== %-38s ' "$doc"
  ok=1
  if [ "$doc" = "$target_fa" ]; then
    (
      cd "$dir"
      mkdir -p build/references
      cp -f references/refs.bib build/references/refs.bib
      xelatex -interaction=nonstopmode -halt-on-error -output-directory=build "$base" > build/pass1.out 2>&1 || exit 1
      ( cd build && BSTINPUTS="..\\styles;" bibtex "$stem" > bibtex.out 2>&1 ) || true
      xelatex -interaction=nonstopmode -halt-on-error -output-directory=build "$base" > build/pass2.out 2>&1 || exit 1
      xelatex -interaction=nonstopmode -halt-on-error -output-directory=build "$base" > build/pass3.out 2>&1 || exit 1
    ) || ok=0
  elif [ "$have_latexmk" -eq 1 ]; then
    ( cd "$dir" && latexmk -pdf -interaction=nonstopmode -halt-on-error -outdir=build "$base" > build/latexmk.out 2>&1 ) || ok=0
  else
    (
      cd "$dir"
      pdflatex -interaction=nonstopmode -halt-on-error -output-directory=build "$base" > build/pass1.out 2>&1 || exit 1
      if [ -f build/"$stem".aux ] && grep -q '\\bibdata' build/"$stem".aux 2>/dev/null \
         && grep -q '\\citation' build/"$stem".aux 2>/dev/null; then
        bibtex build/"$stem" > build/bibtex.out 2>&1 || exit 1
      fi
      pdflatex -interaction=nonstopmode -halt-on-error -output-directory=build "$base" > build/pass2.out 2>&1 || exit 1
      pdflatex -interaction=nonstopmode -halt-on-error -output-directory=build "$base" > build/pass3.out 2>&1 || exit 1
    ) || ok=0
  fi

  if [ "$ok" -eq 1 ] && [ -f "$dir/build/$stem.pdf" ]; then
    pages="$(grep -o '([0-9]\+ pages' "$dir/build/$stem.log" 2>/dev/null | tail -1 | tr -dc '0-9' || true)"
    pages="${pages:-?}"
    [ "$pages" != "?" ] && total=$((total + pages))
    echo "ok, ${pages} pages"
  else
    echo "FAILED"
    tail -20 "$dir"/build/*.out 2>/dev/null || true
    fail=1
  fi
done

echo "---"
echo "total pages: $total"
exit "$fail"
