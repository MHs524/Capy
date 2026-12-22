"""Print the corpus register and flag the entries that still need an audit.

Run from the repository root:

    python code/scripts/audit_datasets.py

Exit status is 0 unless --strict is passed and any entry is still unaudited.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

MANIFEST = Path(__file__).resolve().parent.parent / "data" / "manifest.json"


def load(path: Path = MANIFEST) -> dict:
    return json.loads(path.read_text(encoding="utf8"))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--strict", action="store_true", help="fail when an entry is unaudited")
    parser.add_argument("--manifest", type=Path, default=MANIFEST)
    args = parser.parse_args()

    corpora = load(args.manifest)["corpora"]
    width = max(len(c["name"]) for c in corpora)

    print(f"{'corpus':<{width}}  {'kind':<8} {'status':<9} {'licence':<26} {'used for'}")
    print(f"{'-' * width}  {'-' * 8} {'-' * 9} {'-' * 26} {'-' * 40}")
    pending = []
    unlicensed = []
    for c in corpora:
        if c["status"] != "verified":
            pending.append(c["name"])
        licence = c.get("licence", "verify")
        if licence.strip().lower() in {"verify", "", "unknown"}:
            unlicensed.append(c["name"])
        print(f"{c['name']:<{width}}  {c['kind']:<8} {c['status']:<9} {licence[:26]:<26} {c['used_for']}")

    print()
    print(f"{len(corpora)} corpora, {len(pending)} still to audit")
    for name in pending:
        print(f"  - {name}")

    if unlicensed:
        print(f"{len(unlicensed)} licences unread: a corpus whose licence has not been read on "
              f"its own record may not be redistributed, and must be cited by name only")
        for name in unlicensed:
            print(f"  - {name}")

    if args.strict and (pending or unlicensed):
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
