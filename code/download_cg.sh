#!/bin/bash
# Download FHWA's national NBI files for 1992-2025 (Coding Guide format) and extract one text file per year.
# Usage: download_cg.sh ROOT   (reads ROOT/work/cg_url_list.txt: "YEAR FILENAME" lines written by resolve_cg.py)
ROOT=$1
mkdir -p $ROOT/raw/cg_zip $ROOT/raw/cg_txt
while read y f; do
  [ -s $ROOT/raw/cg_zip/$y.zip ] || curl -s -m 900 --retry 3 -o $ROOT/raw/cg_zip/$y.zip "https://www.fhwa.dot.gov/bridge/nbi/$f"
  python3 -I -c "
import zipfile,sys
z=zipfile.ZipFile(sys.argv[1]); n=max(z.namelist(), key=lambda m: z.getinfo(m).file_size)
open(sys.argv[2],'wb').write(z.read(n))" $ROOT/raw/cg_zip/$y.zip $ROOT/raw/cg_txt/$y.txt
  echo "$y $(wc -l < $ROOT/raw/cg_txt/$y.txt) lines"
done < $ROOT/work/cg_url_list.txt
