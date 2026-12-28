"""Baseline for the BridgeSpan benchmark task: will a component rating drop at the next inspection?

Usage: python baseline.py ROOT  ->  out/baseline_results.csv
Task   : for a pair (t, t+1) with a new routine inspection and no reconstruction, predict rating(t+1) < rating(t)
         for the deck, superstructure and substructure, from what is known in year t.
Split  : the fixed split by bridge (train / test). Pairs ending 1993-2025 are used for training and testing;
         test pairs 2025-2026 (the first SNBI year) are scored separately.
Models : (1) rating-only Markov baseline: the drop frequency for the current rating, from the training pairs;
         (2) gradient-boosted trees (scikit-learn HistGradientBoostingClassifier) on 29 year-t features.
A 30% random sample of the training pairs (seed 0) keeps the fit runnable on a laptop. All test pairs are scored.
"""
import os
import sys

import numpy as np
import pandas as pd
import pyarrow.parquet as pq
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import average_precision_score, brier_score_loss, roc_auc_score

ROOT = sys.argv[1]
REL = os.path.join(ROOT, "work", "final", "data")
COMP = ["deck", "superstructure", "substructure"]
RAT = ["deck", "superstructure", "substructure", "culvert", "channel"]
NUM = ["age_t", "year_t", "adt", "aadt_truck", "length_ft", "max_span_ft", "spans_main", "deck_area_sqft", "skew_deg",
       "lanes_on", "functional_class", "insp_interval_months", "scour_critical"]
BOOL = ["nhs", "urban"]
CAT = ["state_fips", "material_class", "design_class", "deck_type", "wearing_surface", "deck_protection",
       "rebar_protection", "owner", "posting_class"]
cols = (["split", "year_t1", "new_inspection", "reconstructed_between"] + NUM + BOOL + CAT
        + [f"{r}_t" for r in RAT] + [f"{c}_t1" for c in COMP])
rng = np.random.default_rng(0)
pf = pq.ParquetFile(os.path.join(REL, "bridgespan_transitions.parquet"))
parts = []
for g in range(pf.num_row_groups):
    t = pf.read_row_group(g, columns=cols).to_pandas()
    t = t[(t.new_inspection == True) & (t.reconstructed_between == False) & t.split.isin(["train", "test"])]  # noqa: E712
    y1 = int(t.year_t1.iloc[0])
    if y1 == 2026:
        keep = np.ones(len(t), bool)
    else:
        draw = rng.random(len(t))
        rng.random(len(t))  # unused second draw: keeps the training sample identical to that of version 1.0.0
        keep = np.where(t.split.values == "train", draw < 0.30, True)  # 30% of the training pairs, all test pairs
    parts.append(t[keep])
d = pd.concat(parts, ignore_index=True)
del parts
for r in RAT:
    d[f"{r}_t"] = pd.to_numeric(d[f"{r}_t"], errors="coerce").astype("float32")
for c in COMP:
    d[f"{c}_t1"] = pd.to_numeric(d[f"{c}_t1"], errors="coerce").astype("float32")
for c in NUM:
    d[c] = pd.to_numeric(d[c], errors="coerce").astype("float32")
for c in BOOL:
    d[c] = d[c].map({True: 1.0, False: 0.0}).astype("float32")
d["owner"] = d.owner.astype(str).str[0]
for c in CAT:
    codes = d[c].astype("category").cat.codes.astype("float32")
    d[c] = codes.where(codes >= 0, np.nan)
FEATS = [f"{r}_t" for r in RAT] + NUM + BOOL + CAT
cat_idx = [FEATS.index(c) for c in CAT]
tr = d[(d.split == "train") & (d.year_t1 <= 2025)]
sets = {"test_1993_2025": d[(d.split == "test") & (d.year_t1 <= 2025)], "test_2026_format_change": d[(d.split == "test") & (d.year_t1 == 2026)]}
rows = []
for c in COMP:
    a = tr[tr[f"{c}_t"].notna() & tr[f"{c}_t1"].notna()]
    ya = (a[f"{c}_t1"] < a[f"{c}_t"]).astype(int).values
    freq = pd.Series(ya).groupby(a[f"{c}_t"].values).mean()
    m = HistGradientBoostingClassifier(max_iter=150, learning_rate=0.1, max_leaf_nodes=31, categorical_features=cat_idx,
                                       random_state=0)
    m.fit(a[FEATS].values, ya)
    print(c, "boosting iterations used:", m.n_iter_, flush=True)
    for name, s in sets.items():
        b = s[s[f"{c}_t"].notna() & s[f"{c}_t1"].notna()]
        yb = (b[f"{c}_t1"] < b[f"{c}_t"]).astype(int).values
        p0 = b[f"{c}_t"].map(freq).fillna(ya.mean()).values
        p1 = m.predict_proba(b[FEATS].values)[:, 1]
        for model, p in (("markov_rating_only", p0), ("gradient_boosted_trees", p1)):
            rows.append({"component": c, "evaluated_on": name, "model": model, "train_pairs": len(a), "test_pairs": len(b),
                         "drop_rate_pct": round(100 * yb.mean(), 2), "auroc": round(roc_auc_score(yb, p), 4),
                         "average_precision": round(average_precision_score(yb, p), 4),
                         "brier": round(brier_score_loss(yb, p), 5)})
        print(c, name, rows[-2]["auroc"], rows[-1]["auroc"], flush=True)
os.makedirs(os.path.join(ROOT, "out"), exist_ok=True)
pd.DataFrame(rows).to_csv(os.path.join(ROOT, "out", "baseline_results.csv"), index=False)
print(pd.DataFrame(rows).to_string(index=False))
