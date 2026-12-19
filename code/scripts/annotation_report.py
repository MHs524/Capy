"""Report annotator agreement per stratum from a labelling CSV.

Expected columns: stratum, unit_id, annotator, label. Run from the repository root:

    python code/scripts/annotation_report.py labels.csv
    python code/scripts/annotation_report.py labels.csv --latex

Exit status is 0; agreement below a threshold is a finding to report, not an error.
"""

from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from mhs.data import agreement_by_stratum
from mhs.eval import latex_table


def read_rows(path: Path):
    with path.open(newline="", encoding="utf8") as handle:
        reader = csv.DictReader(handle)
        missing = {"stratum", "unit_id", "annotator", "label"} - set(reader.fieldnames or [])
        if missing:
            raise SystemExit(f"{path} is missing columns: {sorted(missing)}")
        for row in reader:
            yield row["stratum"], row["unit_id"], row["label"]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", type=Path)
    parser.add_argument("--latex", action="store_true", help="print a booktabs table")
    args = parser.parse_args()

    records = agreement_by_stratum(read_rows(args.csv))
    if not records:
        print("no labelled units found")
        return 1

    if args.latex:
        print(
            latex_table(
                ["stratum", "units", "annotators", "alpha"],
                [
                    [str(r["stratum"]), str(r["units"]), str(r["annotators"]), f"{r['alpha']:.3f}"]
                    for r in records
                ],
                "Inter-annotator agreement by stratum, nominal Krippendorff alpha.",
                "agreement",
            )
        )
        return 0

    width = max(len(str(r["stratum"])) for r in records)
    print(f"{'stratum':<{width}}  {'units':>6}  {'annotators':>10}  {'alpha':>6}")
    for r in records:
        print(
            f"{str(r['stratum']):<{width}}  {r['units']:>6}  {r['annotators']:>10}  "
            f"{r['alpha']:>6.3f}"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
