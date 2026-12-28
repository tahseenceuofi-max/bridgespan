"""How reliable is the location rule? Simulate a statewide renumbering.

Usage: python link_test.py ROOT
For a pair of years, take the bridges whose structure number did NOT change (the truth), hide the numbers, and
let the location rule (within 100 m, year built within 1 year, length within 20%, unique in both directions)
link all of one year's records to all of the next year's. Writes out/link_test.csv.
  precision = correct links / links made;  recall = correct links / bridges present in both years
"""
import math
import os
import sys

import pandas as pd
import pyarrow.parquet as pq

ROOT = sys.argv[1]
PY = os.path.join(ROOT, "work", "panel_years")
COLS = ["state_fips", "bridge_key", "lat", "lon", "year_built", "length_ft"]
PAIRS = [(1995, 1996), (2004, 2005), (2013, 2014), (2019, 2020), (2024, 2025), (2025, 2026)]


def run(y0, y1):
    a = pq.read_table(os.path.join(PY, f"{y0}.parquet"), columns=COLS).to_pandas().drop_duplicates(COLS[:2], keep=False)
    b = pq.read_table(os.path.join(PY, f"{y1}.parquet"), columns=COLS).to_pandas().drop_duplicates(COLS[:2], keep=False)
    akeys = set(zip(a.state_fips, a.bridge_key))
    truth = sum(1 for k in zip(b.state_fips, b.bridge_key) if k in akeys)
    ag = a[a.lat.notna() & a.lon.notna()]
    grid = {}
    for r in ag.itertuples(index=False):
        grid.setdefault((r.state_fips, round(r.lat, 2), round(r.lon, 2)), []).append(r)
    acoord = set(zip(ag.state_fips, ag.bridge_key))
    cand, eligible = {}, 0
    for r in b[b.lat.notna() & b.lon.notna()].itertuples(index=False):
        if (r.state_fips, r.bridge_key) in acoord:
            eligible += 1
        hits = set()
        cos = math.cos(math.radians(r.lat))
        for dla in (-0.01, 0, 0.01):
            for dlo in (-0.01, 0, 0.01):
                for p in grid.get((r.state_fips, round(r.lat + dla, 2), round(r.lon + dlo, 2)), ()):
                    if math.hypot((p.lon - r.lon) * 111_320 * cos, (p.lat - r.lat) * 111_320) > 100:
                        continue
                    if not (p.year_built == p.year_built and r.year_built == r.year_built
                            and abs(p.year_built - r.year_built) <= 1):
                        continue
                    if not (p.length_ft and r.length_ft and 0.8 <= r.length_ft / p.length_ft <= 1.25):
                        continue
                    hits.add(p.bridge_key)
        if len(hits) == 1:
            cand[(r.state_fips, r.bridge_key)] = hits.pop()
    taken = {}
    for (st, _), k in cand.items():
        taken[(st, k)] = taken.get((st, k), 0) + 1
    links = {k: v for k, v in cand.items() if taken[(k[0], v)] == 1}
    correct = sum(1 for (st, k), v in links.items() if k == v)
    wrong_known = sum(1 for (st, k), v in links.items() if k != v and (st, k) in akeys)
    return {"year_t": y0, "year_t1": y1, "bridges_in_both_years": truth, "with_coordinates_in_both": eligible,
            "links_made": len(links), "correct": correct, "wrong_for_a_bridge_with_known_match": wrong_known,
            "precision_pct": round(100 * correct / max(1, correct + wrong_known), 3),
            "recall_pct": round(100 * correct / truth, 2),
            "recall_with_coordinates_pct": round(100 * correct / max(1, eligible), 2)}


if __name__ == "__main__":
    rows = []
    for y0, y1 in PAIRS:
        rows.append(run(y0, y1))
        print(rows[-1], flush=True)
    pd.DataFrame(rows).to_csv(os.path.join(ROOT, "out", "link_test.csv"), index=False)
