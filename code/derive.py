"""Derived tables from the final panel.

Usage: python derive.py ROOT [--bridges-only]
Reads  work/final/data/panel/bridgespan_panel_YYYY.parquet
Writes work/final/data/bridgespan_transitions.parquet  one row per bridge and consecutive pair of years (t, t+1)
       work/final/data/bridgespan_bridges.parquet      one row per bridge_uid
"""
import glob
import hashlib
import os
import sys

import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq

ROOT = sys.argv[1]
REL = os.path.join(ROOT, "work", "final", "data")
RATINGS = ["deck", "superstructure", "substructure", "culvert", "channel"]
SPLIT_SALT = "bridgespan-v1"
S, I, F, B = pa.string(), pa.int64(), pa.float64(), pa.bool_()
# attributes of the bridge in year t, copied as model features
STATIC = [("state_fips", I), ("year_built", I), ("year_reconstructed", I), ("material_class", S), ("design_class", S),
          ("deck_type", S), ("wearing_surface", S), ("deck_protection", S), ("rebar_protection", S), ("owner", S),
          ("nhs", B), ("functional_class", I), ("urban", B), ("lanes_on", I), ("adt", I), ("aadt_truck", I),
          ("length_ft", F), ("max_span_ft", F), ("spans_main", I), ("deck_area_sqft", F), ("skew_deg", I),
          ("scour_critical", I), ("posting_class", S), ("insp_interval_months", I)]
TSCHEMA = pa.schema(
    [("bridge_uid", S), ("year_t", I), ("year_t1", I), ("age_t", I)] + STATIC
    + [(f"{r}{s}", S) for r in RATINGS for s in ("_t", "_t1")]
    + [("lowest_rating_t", S), ("lowest_rating_t1", S), ("condition_class_t", S), ("condition_class_t1", S),
       ("new_inspection", B), ("reconstructed_between", B), ("format_change", B), ("format_only_pair", B),
       ("temp_codes_t1", I), ("split", S)])


def split_of(uid):
    """Fixed split by bridge, so no bridge is in more than one part: 70% train, 10% validation, 20% test."""
    h = int(hashlib.sha256((SPLIT_SALT + uid).encode()).hexdigest()[:8], 16) % 100
    return "train" if h < 70 else ("validation" if h < 80 else "test")


def years():
    return sorted(int(os.path.basename(p)[-12:-8]) for p in glob.glob(os.path.join(REL, "panel", "bridgespan_panel_*.parquet")))


def read(y, cols):
    return pq.read_table(os.path.join(REL, "panel", f"bridgespan_panel_{y}.parquet"), columns=cols)


def transitions(ys):
    cols = (["bridge_uid", "dup_id_in_year", "source_format", "temp_codes", "routine_insp_ym", "condition_class",
             "lowest_rating"] + [c for c, _ in STATIC] + RATINGS)
    writer = pq.ParquetWriter(os.path.join(REL, "bridgespan_transitions.parquet"), TSCHEMA, compression="zstd",
                              compression_level=9)
    total, splits, prev, prev_y = 0, {}, None, None
    for y in ys:
        cur = read(y, cols).to_pandas()
        cur = cur[~cur.dup_id_in_year].drop(columns=["dup_id_in_year"]).set_index("bridge_uid")
        cur = cur[~cur.index.duplicated(keep=False)]
        if prev is not None and y == prev_y + 1:
            j = prev.join(cur[RATINGS + ["condition_class", "lowest_rating", "year_reconstructed", "routine_insp_ym",
                                         "source_format", "temp_codes"]], how="inner", lsuffix="_t", rsuffix="_t1")
            out = pd.DataFrame({"bridge_uid": j.index, "year_t": y - 1, "year_t1": y})
            out["age_t"] = (y - 1 - j.year_built).values
            for c, _ in STATIC:
                out[c] = j[c + "_t"].values if c + "_t" in j.columns else j[c].values
            for r in RATINGS + ["lowest_rating", "condition_class"]:
                out[f"{r}_t"] = j[f"{r}_t"].values
                out[f"{r}_t1"] = j[f"{r}_t1"].values
            a, b = j.routine_insp_ym_t, j.routine_insp_ym_t1
            ni = (a != b).astype(object)
            ni[a.isna() | b.isna()] = None
            out["new_inspection"] = ni.values
            r0, r1 = j.year_reconstructed_t, j.year_reconstructed_t1
            out["reconstructed_between"] = ((r1.fillna(-1) != r0.fillna(-1)) & (r1 >= y - 1)).values
            fc = (j.source_format_t.values != j.source_format_t1.values)
            out["format_change"] = fc
            fo = pd.Series(fc & (ni.values == False), dtype=object)  # noqa: E712
            fo[pd.isna(ni.values) & fc] = None
            out["format_only_pair"] = fo.values
            out["temp_codes_t1"] = j.temp_codes_t1.values
            out["split"] = [split_of(u) for u in j.index]
            arrays = []
            for f in TSCHEMA:
                col = out[f.name]
                if f.type == I:
                    arrays.append(pa.array(pd.to_numeric(col, errors="coerce").round().astype("Int64"), type=I))
                elif f.type == F:
                    arrays.append(pa.array(pd.to_numeric(col, errors="coerce").astype("float64"), type=F, from_pandas=True))
                else:
                    arrays.append(pa.array(col.astype(object).where(col.notna(), None).tolist(), type=f.type))
            writer.write_table(pa.Table.from_arrays(arrays, schema=TSCHEMA))
            total += len(out)
            for k, v in out.split.value_counts().items():
                splits[k] = splits.get(k, 0) + int(v)
            print("transitions", y - 1, y, len(out), flush=True)
            del out, j
        prev, prev_y = cur, y
    writer.close()
    print("transitions total", total, splits, flush=True)


def bridges(ys):
    cols = ["bridge_uid", "state_fips", "county", "bridge_id", "lat", "lon", "coord_encoding", "owner", "year_built",
            "material_class", "design_class", "length_ft", "deck_area_sqft", "source_format"]
    agg = None
    for y in ys:
        cur = read(y, cols).to_pandas().drop_duplicates("bridge_uid").set_index("bridge_uid")
        good = cur.lat.notna() & cur.coord_encoding.isin(["dms", "decimal"])
        loc = cur.loc[good, ["lat", "lon", "source_format"]].rename(columns={"source_format": "location_source"})
        loc["location_year"] = y
        att = cur[["state_fips", "county", "bridge_id", "owner", "material_class", "design_class", "length_ft",
                   "deck_area_sqft"]].rename(columns={"bridge_id": "latest_bridge_id"})
        att["last_year"] = y
        yb = cur.loc[cur.year_built.notna(), ["year_built"]]
        if agg is None:
            agg = att.copy()
            agg["first_year"], agg["n_years"] = y, 1
            agg = agg.join(yb).join(loc)
        else:
            new = att.index.difference(agg.index)
            old = att.index.intersection(agg.index)
            agg.loc[old, att.columns] = att.loc[old].values
            agg.loc[old, "n_years"] += 1
            add = att.loc[new].copy()
            add["first_year"], add["n_years"] = y, 1
            agg = pd.concat([agg, add])
            i1 = yb.index.intersection(agg.index)
            agg.loc[i1, "year_built"] = yb.loc[i1, "year_built"].values
            i2 = loc.index.intersection(agg.index)
            agg.loc[i2, loc.columns] = loc.loc[i2].values
        print("bridges", y, len(agg), flush=True)
    agg = agg.reset_index().rename(columns={"index": "bridge_uid"})
    agg["split"] = agg.bridge_uid.map(split_of)
    order = [("bridge_uid", S), ("state_fips", I), ("county", I), ("latest_bridge_id", S), ("first_year", I),
             ("last_year", I), ("n_years", I), ("year_built", I), ("material_class", S), ("design_class", S),
             ("owner", S), ("length_ft", F), ("deck_area_sqft", F), ("lat", F), ("lon", F), ("location_year", I),
             ("location_source", S), ("split", S)]
    arrays = []
    for name, typ in order:
        col = agg[name]
        if typ == I:
            arrays.append(pa.array(pd.to_numeric(col, errors="coerce").round().astype("Int64"), type=I))
        elif typ == F:
            arrays.append(pa.array(pd.to_numeric(col, errors="coerce").astype("float64"), type=F, from_pandas=True))
        else:
            arrays.append(pa.array(col.astype(object).where(col.notna(), None).tolist(), type=S))
    pq.write_table(pa.Table.from_arrays(arrays, names=[n for n, _ in order]),
                   os.path.join(REL, "bridgespan_bridges.parquet"), compression="zstd", compression_level=9)
    print("bridges total", len(agg), flush=True)


if __name__ == "__main__":
    ys = years()
    if "--bridges-only" not in sys.argv:
        transitions(ys)
    bridges(ys)
