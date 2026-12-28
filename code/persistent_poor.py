"""Number of consecutive years in Poor condition for the bridges of the latest inventories.
Usage: python persistent_poor.py ROOT
Reads the yearly files ROOT/work/final/data/panel/bridgespan_panel_YYYY.parquet and writes tables to ROOT/out/paper/."""
import sys, os, glob
import numpy as np, pandas as pd
ROOT = sys.argv[1]; OUT = os.path.join(ROOT, "out", "paper"); os.makedirs(OUT, exist_ok=True)
parts = []
for y in range(1992, 2027):
    fs = [os.path.join(ROOT, "work", "final", "data", "panel", f"bridgespan_panel_{y}.parquet")]
    d = pd.concat([pd.read_parquet(f, columns=["bridge_uid", "condition_class", "adt", "superstructure"]) for f in fs]); d["year"] = y; parts.append(d)
d = pd.concat(parts, ignore_index=True); del parts
d["uid"] = pd.factorize(d.bridge_uid)[0]
res = {}
for last in (2025, 2026):
    cur = d[(d.year == last) & (d.condition_class == "P")][["uid", "adt"]].copy()
    cur["run"] = 1
    alive = cur.uid.values
    for y in range(last - 1, 1991, -1):
        prev = d[(d.year == y) & (d.condition_class == "P")].uid.values
        still = np.isin(alive, prev)
        alive = alive[still]
        if len(alive) == 0: break
        cur.loc[cur.uid.isin(alive), "run"] += 1
    n = len(cur)
    res[last] = {"poor": n, "median_years": float(cur.run.median()), "ge5": int((cur.run >= 5).sum()), "ge10": int((cur.run >= 10).sum()), "ge15": int((cur.run >= 15).sum()),
                 "ge20": int((cur.run >= 20).sum()), "pct_ge10": round(100 * (cur.run >= 10).mean(), 1), "pct_ge15": round(100 * (cur.run >= 15).mean(), 1),
                 "adt_ge10_million": round(cur.loc[cur.run >= 10, "adt"].sum() / 1e6, 1), "adt_poor_million": round(cur.adt.sum() / 1e6, 1)}
    cur.run.value_counts().sort_index().to_csv(os.path.join(OUT, f"years_in_poor_condition_{last}.csv"))
print(pd.DataFrame(res).to_string())
pd.DataFrame(res).to_csv(os.path.join(OUT, "persistent_poor_summary.csv"))
