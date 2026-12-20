"""Check a field capture sheet before a visit is signed off.

    python code/scripts/check_capture_sheet.py captures.csv
    python code/scripts/check_capture_sheet.py captures.csv --strict

Exit status is 1 when the sheet has errors, or when --strict is passed and there are
warnings. Run it while the vehicle is still in the water.
"""

from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from mhs.data.capture import check_rows


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", type=Path)
    parser.add_argument("--strict", action="store_true")
    args = parser.parse_args()

    with args.csv.open(newline="", encoding="utf8") as handle:
        rows = list(csv.DictReader(handle))

    report = check_rows(rows)
    print(report.summary())

    if not report.ok:
        return 1
    if args.strict and report.warnings:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
