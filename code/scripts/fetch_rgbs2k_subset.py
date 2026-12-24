"""Fetch a subset of RGBS2K by ranged requests, without downloading the whole archive.

The full record is 10.4 GB and this connection sustains about 140 kB/s, so a first
real-data arm cannot wait for it. The archive's central directory is at the end, which
means a sparse local file holding only the tail can be listed by `zipfile`; the
members of interest can then be fetched as byte ranges and written into the sparse
file at their offsets, and extracted from it.

    python code/scripts/fetch_rgbs2k_subset.py --pairs 60 --out data/raw/rgbs2k_subset

Writes <out>/RGB/..., <out>/SNR/... and <out>/manifest.csv, and deletes the sparse
scratch file. Rerunning resumes: members already present are skipped.
"""

from __future__ import annotations

import argparse
import csv
import os
import time
import urllib.request
import zipfile

URL = "https://zenodo.org/records/19114162/files/RGBS2K.zip"
SIZE = 10_418_274_368
DIRS = ("RGB/Imgs", "RGB/Msks", "SNR/Imgs", "SNR/Msks")


def ranged(url: str, start: int, end: int, attempts: int = 5) -> bytes:
    """Ranged GET with retries: this link drops connections mid-body regularly."""
    last: Exception | None = None
    for k in range(attempts):
        try:
            req = urllib.request.Request(url, headers={"Range": f"bytes={start}-{end}"})
            with urllib.request.urlopen(req, timeout=180) as r:
                return r.read()
        except Exception as exc:  # noqa: BLE001 - retry anything the network raises
            last = exc
            time.sleep(3 * (k + 1))
    raise RuntimeError(f"range {start}-{end} failed after {attempts} attempts: {last}")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--pairs", type=int, default=60)
    ap.add_argument("--out", default="data/raw/rgbs2k_subset")
    ap.add_argument("--seed", type=int, default=0)
    args = ap.parse_args()

    os.makedirs("data/raw", exist_ok=True)
    scratch = "data/raw/RGBS2K_sparse.zip"
    tail_bytes = 2_000_000

    if not os.path.exists(scratch) or os.path.getsize(scratch) != SIZE:
        print("creating sparse scratch file with the archive tail...")
        tail = ranged(URL, SIZE - tail_bytes, SIZE - 1)
        with open(scratch, "wb") as handle:
            handle.truncate(SIZE)
            handle.seek(SIZE - len(tail))
            handle.write(tail)

    z = zipfile.ZipFile(scratch)
    info = {i.filename: i for i in z.infolist()}

    stems = sorted({
        n.split("/")[-1].rsplit("_", 1)[0]
        for n in info
        if n.startswith("RGBS2K/RGB/Imgs/") and n.endswith(".png")
    })
    complete = [
        s for s in stems
        if all(any(f"/{d}/{s}_" in n for n in info) for d in DIRS)
    ]
    step = max(1, len(complete) // args.pairs)
    chosen = complete[::step][: args.pairs]
    print(f"{len(complete)} paired stems available; fetching {len(chosen)}")

    os.makedirs(args.out, exist_ok=True)
    manifest = []
    for k, stem in enumerate(chosen):
        rows = {}
        for d in DIRS:
            name = next(n for n in info if n.startswith(f"RGBS2K/{d}/{stem}_"))
            target = os.path.join(args.out, d, os.path.basename(name))
            if os.path.exists(target):
                rows[d] = target
                continue
            i = info[name]
            end = min(i.header_offset + i.compress_size + 2048, SIZE - 1)
            chunk = ranged(URL, i.header_offset, end)
            with open(scratch, "r+b") as handle:
                handle.seek(i.header_offset)
                handle.write(chunk)
            os.makedirs(os.path.dirname(target), exist_ok=True)
            z2 = zipfile.ZipFile(scratch)
            with z2.open(name) as src, open(target, "wb") as dst:
                dst.write(src.read())
            rows[d] = target
        manifest.append({"stem": stem, **rows})
        if (k + 1) % 10 == 0:
            print(f"  {k + 1}/{len(chosen)} pairs")

    with open(os.path.join(args.out, "manifest.csv"), "w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=["stem", *DIRS])
        writer.writeheader()
        writer.writerows(manifest)

    os.remove(scratch)
    print(f"wrote {len(manifest)} pairs to {args.out}; scratch removed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
