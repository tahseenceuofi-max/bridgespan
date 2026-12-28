"""Collect the headline numbers used in the README and the paper into out/stats.json."""
import glob, json, os, sys
import pandas as pd, pyarrow.parquet as pq
ROOT = sys.argv[1]; D = os.path.join(ROOT, "work", "final", "data"); OUT = os.path.join(ROOT, "out")
REL = os.path.join(ROOT, "work", "release")
s = {}
files = sorted(glob.glob(os.path.join(D, "panel", "*.parquet")))
s["records_total"] = sum(pq.ParquetFile(f).metadata.num_rows for f in files)
s["n_columns"] = len(pq.read_schema(files[0]).names)
b = pq.read_table(os.path.join(D, "bridgespan_bridges.parquet")).to_pandas()
s["bridges_total"] = len(b); s["bridges_all_35_years"] = int((b.n_years == 35).sum())
s["bridges_with_location_pct"] = round(100 * b.lat.notna().mean(), 2)
pf = pq.ParquetFile(os.path.join(D, "bridgespan_transitions.parquet"))
s["transitions_total"] = pf.metadata.num_rows
sp = pq.read_table(os.path.join(D, "bridgespan_transitions.parquet"), columns=["split"]).to_pandas().split.value_counts()
s["split"] = {k: int(v) for k, v in sp.items()}
v = pd.read_csv(os.path.join(OUT, "validation_national.csv"))
s["count_exact_years"] = [int(y) for y in v[v["diff"] == 0].year]
s["count_max_abs_diff_pct_1992_2009"] = float(v[v.year <= 2009].diff_pct.abs().max())
g = v[v.fhwa_G.notna()].copy()
g["d"] = (g.bs_G - g.fhwa_G).abs() + (g.bs_F - g.fhwa_F).abs() + (g.bs_P - g.fhwa_P).abs()
s["gfp_years"] = len(g); s["gfp_exact_years"] = int((g.d == 0).sum()); s["gfp_max_abs_diff_sum"] = int(g.d.max())
s["count_2026_diff"] = int(v[v.year == 2026]["diff"].iloc[0])
t26 = pq.read_table(files[-1]).to_pandas(); t25 = pq.read_table(files[-2]).to_pandas()
s["records_2026"] = len(t26); s["no_rating_2026"] = int(t26.condition_class.isna().sum())
s["temp_code_share_2026_pct"] = round(100 * (t26.temp_codes > 0).mean(), 1)
s["location_2026_pct"] = round(100 * t26.lat.notna().mean(), 2)
s["noinsp_2026_pct"] = round(100 * t26.routine_insp_ym.isna().mean(), 1)
s["work_year_2026_pct"] = round(100 * t26.year_reconstructed.notna().mean(), 1)
s["reconstructed_2025_pct"] = round(100 * t25.year_reconstructed.notna().mean(), 1)
s["missing_pct_2025_vs_2026"] = {c: [round(100 * t25[c].isna().mean(), 2), round(100 * t26[c].isna().mean(), 2)]
                                 for c in ["scour_critical", "posting_class", "material_class", "inv_rf", "urban", "functional_class",
                                           "design_class", "deck_type", "wearing_surface", "aadt_truck", "adt"]}
s["link_2026"] = {k: int(x) for k, x in t26.link_method.value_counts().items()}
s["linked_2025_to_2026_pct"] = round(100 * t25.bridge_uid.isin(set(t26.bridge_uid)).mean(), 2)
dup = [(round(100 * pq.read_table(f, columns=["dup_id_in_year"]).to_pandas().dup_id_in_year.mean(), 3), int(f[-12:-8])) for f in files]
s["dup_id_max_pct"] = max(dup)
l = pd.read_csv(os.path.join(REL, "link_summary.csv"))
s["link_totals"] = {c: int(l[c].sum()) for c in ["exact", "exact_gap", "location", "location_lookback", "leading_zeros", "previous_id", "new"]}
l["nf"] = 100 * l.previous_year_bridges_not_found / l.previous_year_bridges.where(l.previous_year_bridges > 0)
s["not_found_pct_by_year"] = {int(y): round(float(x), 2) for y, x in zip(l.year, l.nf) if x == x}
s["link_test"] = pd.read_csv(os.path.join(OUT, "link_test.csv")).to_dict("records")
c = pd.read_csv(os.path.join(OUT, "rating_change_by_year.csv")).set_index("year_t1")
s["change"] = {int(y): {k: (None if pd.isna(x) else float(x)) for k, x in c.loc[y].items()} for y in (2024, 2025, 2026)}
a = pd.read_csv(os.path.join(OUT, "format_agreement_2025.csv"))
s["agreement_matched"] = int(a.bridges_matched.iloc[0]); s["agreement"] = {r.variable: r.agree_pct for r in a.itertuples()}
lr = pd.read_csv(os.path.join(OUT, "load_rating_check_2025.csv"))
lr["rf"] = lr.rating_method_cg.astype(str).isin(list("678DEF"))
s["load_rating"] = {("rf_methods" if k else "tonnage_methods"): {"bridges": int(x.bridges.sum()), "median_ratio": round(float((x.median_ratio * x.bridges).sum() / x.bridges.sum()), 3), "within_5pct": float(x.share_within_5pct.max())} for k, x in lr.groupby("rf")}
if os.path.exists(os.path.join(OUT, "baseline_results.csv")):
    s["baseline"] = pd.read_csv(os.path.join(OUT, "baseline_results.csv")).to_dict("records")
s["idaho_rows"] = int(sum(pq.read_table(f, filters=[("state_fips", "=", 16)], columns=["year"]).num_rows for f in files))
json.dump(s, open(os.path.join(OUT, "stats.json"), "w"), indent=1)
print(json.dumps({k: s[k] for k in ["records_total", "n_columns", "bridges_total", "bridges_all_35_years", "transitions_total", "split", "count_exact_years", "count_max_abs_diff_pct_1992_2009", "gfp_exact_years", "gfp_years", "gfp_max_abs_diff_sum", "linked_2025_to_2026_pct", "link_2026", "link_totals", "dup_id_max_pct", "bridges_with_location_pct", "temp_code_share_2026_pct", "no_rating_2026", "missing_pct_2025_vs_2026"]}, indent=0))
