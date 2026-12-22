#!/usr/bin/env bash
# Fetch RGBS2K (CC-BY 4.0, Zenodo 19114162) as parallel ranged requests.
#
# The record is a single 10.4 GB archive and a single stream from this network
# ran at about 160 kB/s, which is eighteen hours. Range requests are supported,
# so the archive is fetched as NPARTS contiguous chunks and concatenated. Each
# chunk resumes on its own, which also survives an interruption of the machine.
#
#   bash gpu_run/../../code/scripts/fetch_rgbs2k.sh [nparts]
#
# Writes data/raw/RGBS2K.zip and verifies the MD5 published with the record.
set -uo pipefail

URL="https://zenodo.org/records/19114162/files/RGBS2K.zip"
SIZE=10418274368
MD5=63425b0b135f66fcb2b1494db93beb57
NPARTS="${1:-12}"

cd "$(dirname "$0")/../.."
mkdir -p data/raw
cd data/raw

part_len=$(( (SIZE + NPARTS - 1) / NPARTS ))
echo "archive $SIZE bytes in $NPARTS parts of about $part_len bytes"

fetch_part() {
  local i=$1
  local start=$(( i * part_len ))
  local end=$(( start + part_len - 1 ))
  [ "$end" -ge "$SIZE" ] && end=$(( SIZE - 1 ))
  local want=$(( end - start + 1 ))
  local file="part_$i"
  local have
  while :; do
    have=$( [ -f "$file" ] && stat -c %s "$file" || echo 0 )
    [ "$have" -ge "$want" ] && break
    curl -sS --fail -r "$(( start + have ))-$end" "$URL" >> "$file" || sleep 5
  done
  echo "part $i done ($want bytes)"
}

for i in $(seq 0 $(( NPARTS - 1 ))); do fetch_part "$i" & done
wait

cat $(for i in $(seq 0 $(( NPARTS - 1 ))); do printf 'part_%s ' "$i"; done) > RGBS2K.zip
actual=$(stat -c %s RGBS2K.zip)
echo "assembled $actual bytes (expected $SIZE)"
if command -v md5sum >/dev/null 2>&1; then
  sum=$(md5sum RGBS2K.zip | cut -d' ' -f1)
  echo "md5 $sum"
  [ "$sum" = "$MD5" ] && echo "checksum ok" || { echo "CHECKSUM MISMATCH" >&2; exit 1; }
fi
