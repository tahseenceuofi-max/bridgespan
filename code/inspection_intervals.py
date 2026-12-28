"""Intervals between successive routine inspection dates reported for each bridge, 1993-2025.
Usage: python inspection_intervals.py ROOT
Reads the yearly files ROOT/work/final/data/panel/bridgespan_panel_YYYY.parquet and writes tables to ROOT/out/paper/."""
import sys, os, glob
import numpy as np, pandas as pd
ROOT = sys.argv[1]; OUT = os.path.join(ROOT, "out", "paper"); os.makedirs(OUT, exist_ok=True)
parts = []
for y in range(1992, 2026):
    fs = [os.path.join(ROOT, "work", "final", "data", "panel", f"bridgespan_panel_{y}.parquet")]
    d = pd.concat([pd.read_parquet(f, columns=["bridge_uid", "routine_insp_ym", "condition_class", "insp_interval_months", "state_fips"]) for f in fs])
    d["year"] = y
    parts.append(d)
d = pd.concat(parts, ignore_index=True); del parts
d["uid"] = pd.factorize(d.bridge_uid)[0]; d = d.drop(columns="bridge_uid")
d = d.sort_values(["uid", "year"], kind="stable").reset_index(drop=True)
ym = d.routine_insp_ym
d["m"] = (ym // 100) * 12 + (ym % 100)            # months since year 0
same = d.uid.eq(d.uid.shift())
d["prev_m"] = d.m.shift().where(same)
d["prev_year"] = d.year.shift().where(same)
d["prev_class"] = d.condition_class.shift().where(same)
new = same & d.m.notna() & d.prev_m.notna() & (d.m != d.prev_m) & (d.year - d.prev_year == 1)
iv = d.loc[new, ["year", "state_fips", "prev_class", "insp_interval_months"]].copy()
iv["months"] = (d.m - d.prev_m)[new].astype(int)
n_all = len(iv)
bad = (iv.months <= 0) | (iv.months > 120)
print("pairs with a new date", n_all, "| dropped (date earlier than before or more than 120 months later)", int(bad.sum()), f"{100*bad.mean():.2f}%")
iv = iv[~bad]
iv["period"] = pd.cut(iv.year, [1992, 2004, 2014, 2025], labels=["1993-2004", "2005-2014", "2015-2025"])
bins = [0, 12, 24, 27, 48, 120]; labs = ["<=12", "13-24", "25-27", "28-48", ">48"]
iv["band"] = pd.cut(iv.months, bins, labels=labs)
def summ(g):
    s = g.band.value_counts(normalize=True).reindex(labs).mul(100).round(2)
    return pd.Series({"intervals": len(g), "median_months": g.months.median(), "mean_months": round(g.months.mean(), 1), **{f"pct_{k}": v for k, v in s.items()}})
t1 = iv.groupby("period", observed=True).apply(summ); t1.loc["1993-2025"] = summ(iv)
t1.to_csv(os.path.join(OUT, "inspection_intervals_by_period.csv")); print(t1.to_string())
t2 = iv[iv.prev_class.isin(["G", "F", "P"])].groupby(["period", "prev_class"], observed=True).apply(summ)
t2.to_csv(os.path.join(OUT, "inspection_intervals_by_condition.csv")); print(t2.to_string())
t3 = iv.groupby("year").apply(lambda g: pd.Series({"intervals": len(g), "median": g.months.median(), "pct_le12": round(100*(g.months <= 12).mean(), 2),
      "pct_13_24": round(100*g.months.between(13, 24).mean(), 2), "pct_gt24": round(100*(g.months > 24).mean(), 2), "pct_gt27": round(100*(g.months > 27).mean(), 2), "pct_gt48": round(100*(g.months > 48).mean(), 2)}))
t3.to_csv(os.path.join(OUT, "inspection_intervals_by_year.csv")); print(t3.to_string())
# designated interval (Item 91) in 2025
d25 = d[d.year == 2025]
des = d25.insp_interval_months.value_counts(normalize=True).mul(100).round(2).head(8); print("designated interval 2025 (%)"); print(des.to_string())
des.to_csv(os.path.join(OUT, "designated_interval_2025.csv"))
# states: share of intervals above 27 months, 2015-2025
st = iv[iv.period == "2015-2025"].groupby("state_fips").apply(lambda g: pd.Series({"n": len(g), "pct_gt27": round(100*(g.months > 27).mean(), 2), "pct_le12": round(100*(g.months <= 12).mean(), 2), "median": g.months.median()}))
st.to_csv(os.path.join(OUT, "inspection_intervals_by_state_2015_2025.csv"))
print(st.pct_gt27.describe().round(2).to_string()); print(st.sort_values("pct_gt27", ascending=False).head(6).to_string())
