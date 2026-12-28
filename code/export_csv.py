"""CSV copies: the panel as one CSV per year in two zip parts, bridges.csv.gz, and the Idaho sample."""
import glob, gzip, io, os, sys, zipfile
import pyarrow as pa, pyarrow.csv as pcsv, pyarrow.parquet as pq, pyarrow.compute as pc
ROOT = sys.argv[1]; D = os.path.join(ROOT, "work", "final", "data"); U = os.path.join(ROOT, "work", "final", "upload")
os.makedirs(U, exist_ok=True)
files = sorted(glob.glob(os.path.join(D, "panel", "bridgespan_panel_*.parquet")))


def csv_bytes(t):
    buf = io.BytesIO()
    pcsv.write_csv(t, buf)
    return buf.getvalue()


for y0, y1 in [(1992, 2003), (2004, 2015), (2016, 2026)]:  # three parts keep every file well under 500 MB
    with zipfile.ZipFile(os.path.join(U, f"bridgespan_panel_{y0}_{y1}_csv.zip"), "w", zipfile.ZIP_DEFLATED,
                         compresslevel=6) as z:
        for f in files:
            if not y0 <= int(os.path.basename(f)[-12:-8]) <= y1:
                continue
            z.writestr("bridgespan_panel_csv/" + os.path.basename(f).replace(".parquet", ".csv"), csv_bytes(pq.read_table(f)))
            print(os.path.basename(f), flush=True)
with gzip.open(os.path.join(U, "bridgespan_bridges.csv.gz"), "wb", compresslevel=6) as g:
    g.write(csv_bytes(pq.read_table(os.path.join(D, "bridgespan_bridges.parquet"))))
idaho = pa.concat_tables([pq.read_table(f, filters=[("state_fips", "=", 16)]) for f in files])
open(os.path.join(U, "bridgespan_sample_idaho.csv"), "wb").write(csv_bytes(idaho))
print("idaho sample", idaho.num_rows)
