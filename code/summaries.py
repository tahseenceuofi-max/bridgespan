"""Year-to-year change rates, overall and split by whether the bridge was re-inspected between the two files.

Usage: python summaries.py ROOT  ->  out/rating_change_by_year.csv
Pairs with the same routine-inspection date in both years cannot contain a real change in condition, so any
change in their ratings comes from recoding: this isolates the effect of the 2026 change of format.
"""
import os, sys
import pandas as pd, pyarrow.parquet as pq
ROOT = sys.argv[1]; REL = os.path.join(ROOT, "work", "final", "data"); OUT = os.path.join(ROOT, "out")
COMP = ["deck", "superstructure", "substructure", "culvert", "channel"]
pf = pq.ParquetFile(os.path.join(REL, "bridgespan_transitions.parquet"))
cols = ["year_t1", "new_inspection", "condition_class_t", "condition_class_t1"] + [f"{c}{s}" for c in COMP for s in ("_t", "_t1")]
rows = []
for g in range(pf.num_row_groups):
    t = pf.read_row_group(g, columns=cols).to_pandas()
    y = int(t.year_t1.iloc[0])
    r = {"year_t1": y, "pairs": len(t), "new_inspection_pct": round(100 * (t.new_inspection == True).mean(), 2)}  # noqa: E712
    for name, sub in (("", t), ("_same_insp", t[t.new_inspection == False]), ("_new_insp", t[t.new_inspection == True])):  # noqa: E712
        if name:
            r["pairs" + name] = len(sub)
        for c in COMP:
            a = pd.to_numeric(sub[f"{c}_t"], errors="coerce"); b = pd.to_numeric(sub[f"{c}_t1"], errors="coerce")
            k = a.notna() & b.notna()
            r[f"{c}_changed_pct{name}"] = round(100 * (a[k] != b[k]).mean(), 2) if k.any() else None
            if not name:
                r[f"{c}_down_pct"] = round(100 * (b[k] < a[k]).mean(), 2)
                r[f"{c}_up_pct"] = round(100 * (b[k] > a[k]).mean(), 2)
        k = sub.condition_class_t.notna() & sub.condition_class_t1.notna()
        r["class_changed_pct" + name] = round(100 * (sub.condition_class_t[k] != sub.condition_class_t1[k]).mean(), 2)
    rows.append(r)
s = pd.DataFrame(rows).sort_values("year_t1"); s.to_csv(os.path.join(OUT, "rating_change_by_year.csv"), index=False)
pd.set_option("display.width", 250)
print(s[["year_t1", "pairs", "new_inspection_pct", "deck_changed_pct", "deck_changed_pct_same_insp", "superstructure_changed_pct_same_insp",
         "substructure_changed_pct_same_insp", "channel_changed_pct_same_insp", "class_changed_pct_same_insp", "deck_changed_pct_new_insp"]].tail(8).to_string(index=False))
