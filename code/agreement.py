"""Format-only agreement: FHWA's 2025 Coding Guide file vs FHWA's SNBI conversion of the same 2025 data.

Usage: python agreement.py ROOT
Both files describe the same bridges in the same year, so any difference comes from the format conversion.
Writes out/format_agreement_2025.csv (per variable) and out/load_rating_check_2025.csv (per rating method).
"""
import os
import sys

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

ROOT = sys.argv[1]
PY = os.path.join(ROOT, "work", "panel_years")
OUT = os.path.join(ROOT, "out")
TOL = {"detour_mi": 0.51, "aadt_truck": 1.01, "lat": 1e-4, "lon": 1e-4, "length_ft": 0.15, "max_span_ft": 0.15, "deck_width_ft": 0.15,
       "deck_area_sqft": 1.5, "inv_rf": 0.015, "opr_rf": 0.015}
VARS = ["county", "lat", "lon", "owner", "nhs", "year_built", "year_reconstructed", "adt", "adt_year", "material_class",
        "spans_main", "max_span_ft", "length_ft", "deck_width_ft", "deck_area_sqft", "deck", "superstructure",
        "substructure", "channel", "culvert", "lowest_rating", "condition_class", "posting_class", "routine_insp_ym",
        "insp_interval_months", "scour_critical", "inv_rf", "opr_rf", "functional_class", "urban", "lanes_on",
        "detour_mi", "aadt_truck", "skew_deg", "design_type", "design_class", "deck_type", "wearing_surface",
        "deck_protection", "rebar_protection"]


def nz(k):
    return k.lstrip("0") or "0"


def main():
    cg = pq.read_table(os.path.join(PY, "2025.parquet")).to_pandas()
    sn = pq.read_table(os.path.join(PY, "2025_snbi.parquet")).to_pandas()
    for d in (cg, sn):
        d["nzkey"] = d.bridge_key.map(nz)
        d.drop_duplicates(["state_fips", "nzkey"], keep=False, inplace=True)
    m = cg.merge(sn, on=["state_fips", "nzkey"], suffixes=("_cg", "_sn"))
    rows = []
    for v in VARS:
        a, b = m[f"{v}_cg"], m[f"{v}_sn"]
        both = a.notna() & b.notna()
        n = int(both.sum())
        if v in TOL or (pd.api.types.is_numeric_dtype(a) and pd.api.types.is_numeric_dtype(b)):
            same = (np.abs(a[both].astype(float) - b[both].astype(float)) <= TOL.get(v, 1e-9))
        else:
            same = a[both].astype(str) == b[both].astype(str)
        rows.append({"variable": v, "bridges_compared": n, "agree_pct": round(100 * same.mean(), 3) if n else None,
                     "missing_only_in_cg": int((a.isna() & b.notna()).sum()),
                     "missing_only_in_snbi": int((a.notna() & b.isna()).sum()),
                     "tolerance": TOL.get(v, "exact")})
    ag = pd.DataFrame(rows)
    ag.insert(0, "bridges_matched", len(m))
    ag.to_csv(os.path.join(OUT, "format_agreement_2025.csv"), index=False)
    print(ag.to_string(index=False))
    # load ratings: ratio of FHWA's converted B.LR.05 to the rating factor computed from Items 65/66
    lr = m[m.inv_rf_cg.notna() & m.inv_rf_sn.notna() & (m.inv_rf_cg > 0)].copy()
    lr["ratio"] = lr.inv_rf_sn / lr.inv_rf_cg
    lr["rf_method"] = lr.rating_method_cg.isin(list("678DEF"))
    g = lr.groupby("rating_method_cg").agg(bridges=("ratio", "size"), median_ratio=("ratio", "median"),
                                           share_within_5pct=("ratio", lambda r: round(float((abs(r - 1) <= .05).mean()), 4)))
    g.to_csv(os.path.join(OUT, "load_rating_check_2025.csv"))
    print(g.to_string())
    print("all bridges: median ratio", round(lr.ratio.median(), 4), "within 5%:", round((abs(lr.ratio - 1) <= .05).mean(), 4),
          "n", len(lr))
    # by state
    st = lr.groupby("state_fips").agg(bridges=("ratio", "size"), median_ratio=("ratio", "median"),
                                      within_5pct=("ratio", lambda r: round(float((abs(r - 1) <= .05).mean()), 4)))
    st.to_csv(os.path.join(OUT, "load_rating_check_2025_by_state.csv"))
    # whole-metre rounding check for B.G.03 / B.G.05: compare FHWA's value with the Coding Guide value rounded
    for v in ("max_span_ft", "deck_width_ft"):
        x = m[m[f"{v}_cg"].notna() & m[f"{v}_sn"].notna()]
        metres = (x[f"{v}_cg"] / 3.280839895).round(1)
        whole = (metres.round(0) * 3.280839895).round(1)
        print(v, "SNBI equals Coding Guide value rounded to whole metres:",
              round(float((abs(whole - x[f"{v}_sn"]) <= 0.15).mean()), 4), "n", len(x))


if __name__ == "__main__":
    main()
