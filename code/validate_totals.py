"""Compare BridgeSpan per-year counts, Good/Fair/Poor shares and deck area with FHWA's published tables."""
import glob, json, os, sys
import pyarrow.parquet as pq
import pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from state_names import FIPS_NAME
root = sys.argv[1]
fh = json.load(open(os.path.join(root, "work", "fhwa_totals.json")))
rows, st_rows = [], []
for f in sorted(glob.glob(os.path.join(root, "work", "panel_years", "*.parquet"))):
    y = int(os.path.basename(f)[:4])
    if y == 2025 and "snbi" in f:
        continue
    df = pq.read_table(f, columns=["state_fips", "condition_class", "deck_area_sqft"]).to_pandas()
    t = fh.get(str(y), {})
    tab = t.get("cond") or t.get("def") or {}
    tot = tab.get("TOTALS", {})
    r = {"year": y, "bridgespan": len(df), "fhwa": tot.get("bridges")}
    r["diff"] = (r["bridgespan"] - r["fhwa"]) if r["fhwa"] else None
    r["diff_pct"] = round(100 * r["diff"] / r["fhwa"], 3) if r["fhwa"] else None
    for k in ("G", "F", "P"):
        r[f"bs_{k}"] = int((df.condition_class == k).sum())
    if "cond" in t:
        c = t["cond"]["TOTALS"]
        r.update({"fhwa_G": c["good"], "fhwa_F": c["fair"], "fhwa_P": c["poor"],
                  "bs_area_sqft": round(df.deck_area_sqft.sum()), "fhwa_area_sqft": c["area_sqft"]})
    rows.append(r)
    cnt = df.state_fips.value_counts()
    for st, n in cnt.items():
        name = FIPS_NAME.get(int(st), str(st))
        f_n = tab.get(name, {}).get("bridges") if tab else None
        st_rows.append({"year": y, "state_fips": int(st), "state": name, "bridgespan": int(n), "fhwa": f_n,
                        "diff": (int(n) - f_n) if f_n is not None else None})
out = pd.DataFrame(rows)
os.makedirs(os.path.join(root, "out"), exist_ok=True)
out.to_csv(os.path.join(root, "out", "validation_national.csv"), index=False)
pd.DataFrame(st_rows).to_csv(os.path.join(root, "out", "validation_by_state.csv"), index=False)
pd.set_option("display.width", 250)
print(out.to_string(index=False))
