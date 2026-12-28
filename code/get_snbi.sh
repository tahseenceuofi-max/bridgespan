#!/bin/bash
# Download FHWA SNBI per-state JSON files for 2025 and 2026 into raw/snbi_all/{year}/
ROOT=$1
for y in 2025 2026; do
  mkdir -p $ROOT/raw/snbi_all/$y
  grep -v -i "all" $ROOT/work/snbi_json_links_$y.txt | while read rel; do
    f=$(basename $rel)
    [ -s $ROOT/raw/snbi_all/$y/$f ] && continue
    curl -s -m 600 --retry 3 -o $ROOT/raw/snbi_all/$y/$f "https://www.fhwa.dot.gov/bridge/nbi/$rel" -w "%{http_code} $f %{size_download}\n"
  done
done
echo DONE
# FHWA's 2025 and 2026 pages link Massachusetts to Mississippi's files; fetch MA directly.
for y in 25 26; do
  [ -s $ROOT/raw/snbi_all/20$y/MA$y.json ] || curl -s -m 600 --retry 3 -o $ROOT/raw/snbi_all/20$y/MA$y.json "https://www.fhwa.dot.gov/bridge/nbi/20$y/JSON/MA$y.json"
done
