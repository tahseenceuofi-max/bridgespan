"""Reported rating histories of two bridges whose failures were investigated by the NTSB.
Usage: python case_histories.py ROOT
Reads the yearly files ROOT/work/final/data/panel/bridgespan_panel_YYYY.parquet and writes ROOT/out/paper/case_histories.csv."""
import sys, os, glob
import pandas as pd
ROOT = sys.argv[1]; OUT = os.path.join(ROOT, "out", "paper"); os.makedirs(OUT, exist_ok=True)
CASES = {"27:9340": "I-35W bridge over the Mississippi River, Minneapolis, Minnesota", "42:027301000030330": "Fern Hollow Bridge, Pittsburgh, Pennsylvania"}
cols = ["bridge_uid", "bridge_id", "link_method", "year_built", "length_ft", "max_span_ft", "material_class", "design_class", "owner", "adt", "deck", "superstructure",
        "substructure", "lowest_rating", "condition_class", "routine_insp_ym", "insp_interval_months", "posting_class", "lat", "lon"]
rows = []
for y in range(1992, 2027):
    for f in [os.path.join(ROOT, "work", "final", "data", "panel", f"bridgespan_panel_{y}.parquet")]:
        d = pd.read_parquet(f, columns=cols); d = d[d.bridge_uid.isin(CASES)]; d.insert(0, "year", y); rows.append(d)
h = pd.concat(rows, ignore_index=True).sort_values(["bridge_uid", "year"])
h.to_csv(os.path.join(OUT, "case_histories.csv"), index=False)
pd.set_option("display.width", 250)
for uid, name in CASES.items():
    g = h[h.bridge_uid == uid]
    print(name, "| years", g.year.min(), "-", g.year.max(), "| n", len(g))
    print(g[["year", "bridge_id", "link_method", "deck", "superstructure", "substructure", "condition_class", "routine_insp_ym", "insp_interval_months", "posting_class", "adt"]].to_string(index=False))
