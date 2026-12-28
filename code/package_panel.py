"""Write the final panel files: one Parquet file per year with a year column and fixed column types.

Usage: python package_panel.py ROOT  ->  work/final/data/panel/bridgespan_panel_YYYY.parquet
"""
import os, sys
import pyarrow as pa, pyarrow.parquet as pq, pyarrow.compute as pc
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
ROOT = sys.argv[1]
SRC = os.path.join(ROOT, "work", "release", "panel")
DST = os.path.join(ROOT, "work", "final", "data", "panel")
os.makedirs(DST, exist_ok=True)
S, I, F, B = pa.string(), pa.int64(), pa.float64(), pa.bool_()
SCHEMA = pa.schema([
    ("year", I), ("bridge_uid", S), ("state_fips", I), ("bridge_id", S), ("link_method", S), ("previous_id", S),
    ("source_format", S), ("format_transition", B), ("county", I), ("lat", F), ("lon", F), ("coord_encoding", S),
    ("owner", S), ("nhs", B), ("year_built", I), ("year_reconstructed", I), ("adt", I), ("adt_year", I),
    ("material_class", S), ("spans_main", I), ("max_span_ft", F), ("length_ft", F), ("deck_width_ft", F),
    ("deck_area_sqft", F), ("deck", S), ("superstructure", S), ("substructure", S), ("channel", S), ("culvert", S),
    ("lowest_rating", S), ("condition_class", S), ("condition_class_reported", S), ("posting_class", S),
    ("routine_insp_ym", I), ("insp_interval_months", I), ("scour_critical", I), ("inv_rf", F), ("opr_rf", F),
    ("rating_method", S), ("material_code_snbi", S), ("scour_code_snbi", S), ("scour_vuln_snbi", S),
    ("posting_code_snbi", S), ("work_code_snbi", S), ("temp_codes", I),
    ("functional_class", I), ("urban", B), ("lanes_on", I), ("detour_mi", F), ("aadt_truck", I), ("skew_deg", I),
    ("design_type", S), ("design_class", S), ("deck_type", S), ("wearing_surface", S), ("deck_protection", S),
    ("rebar_protection", S), ("dup_id_in_year", B)])
for d in sorted(os.listdir(SRC)):
    y = int(d.split("=")[1])
    t = pq.read_table(os.path.join(SRC, d, "part-0.parquet"))
    t = t.append_column("year", pa.array([y] * t.num_rows, I))
    cols = []
    for f in SCHEMA:
        c = t.column(f.name) if f.name in t.column_names else pa.nulls(t.num_rows, f.type)
        if pa.types.is_floating(c.type) and f.type == I:
            c = pc.cast(pc.round(c), I)
        cols.append(c.cast(f.type))
    out = pa.Table.from_arrays(cols, schema=SCHEMA)
    pq.write_table(out, os.path.join(DST, f"bridgespan_panel_{y}.parquet"), compression="zstd", compression_level=9)
    print(y, out.num_rows, flush=True)
