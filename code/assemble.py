"""Assemble the BridgeSpan panel from per-year files and give every bridge a stable identifier.

Usage: python assemble.py ROOT
Inputs : work/panel_years/{1992..2025}.parquet (Coding Guide), work/panel_years/2026.parquet (SNBI)
Outputs: work/release/panel/year=YYYY/part-0.parquet  bridge-year panel, 1992-2026
         work/release/link_summary.csv                how records were linked to earlier years, by year
         work/release/link_log_2026.csv               every 2026 record not linked by an exact number match

A registry keeps, for every bridge_uid, its state, current structure number, the last year it was seen, its last
usable location (and the year of that location), year built and length. Each year's records are linked in order:
  1. exact              same structure number (Item 8 / B.ID.01) as a bridge seen the year before
  2. leading_zeros      (2026 only) numbers equal after removing leading zeros, unique on both sides
  3. previous_id        (2026 only) B.ID.03 names the previous number
  4. exact_gap          same number as a bridge last seen 2 or more years earlier; for gaps over 3 years the year
                        built (within 1 year) or the location (within 500 m) must also agree
  5. location           a bridge seen the year before and not yet linked lies within 100 m, with year built within
                        1 year and length within 20%, unique in both directions (states that renumber)
  6. location_lookback  as 5, but using a bridge or a location from up to 3 years earlier (a bridge that skipped
                        a year, or whose coordinates were unusable the year before)
  7. new                otherwise; bridge_uid = state:number (with ~YYYY when that identifier is already taken)
bridge_uid keeps the number a bridge had when first seen; bridge_id always shows the current number.
"""
import json
import math
import os
import sys

import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq

ROOT = sys.argv[1]
PY = os.path.join(ROOT, "work", "panel_years")
REL = os.path.join(ROOT, "work", "release")
os.makedirs(os.path.join(REL, "panel"), exist_ok=True)
FIRST_YEAR, FIRST_SNBI = 1992, 2026
RADIUS_M, LOOKBACK = 100, 3
ST, KEY, LAST, LAT, LON, LOCY, BUILT, LEN = range(8)


def nz(k):
    return k.lstrip("0") or "0"


def ok(x):
    return x is not None and x == x


def dist_m(lat1, lon1, lat2, lon2):
    dy = (lat2 - lat1) * 111_320
    dx = (lon2 - lon1) * 111_320 * math.cos(math.radians(lat1))
    return math.hypot(dx, dy)


def similar(r, yb, length):
    return (ok(r[BUILT]) and ok(yb) and abs(r[BUILT] - yb) <= 1
            and r[LEN] and length and 0.8 <= length / r[LEN] <= 1.25)


def load(y):
    t = pq.read_table(os.path.join(PY, f"{y}.parquet")).to_pandas()
    if "previous_id" not in t.columns:
        t["previous_id"] = None
    return t


def main():
    reg, key_last, summary = {}, {}, []
    for y in range(FIRST_YEAR, FIRST_SNBI + 1):
        df = load(y)
        n = len(df)
        sts, keys = df.state_fips.tolist(), df.bridge_key.tolist()
        lats, lons = df.lat.tolist(), df.lon.tolist()
        ybs, lens, pids = df.year_built.tolist(), df.length_ft.tolist(), df.previous_id.tolist()
        uid, method, used = [None] * n, [None] * n, set()

        def take(i, u, m):
            uid[i], method[i] = u, m
            used.add(u)

        if y == FIRST_YEAR:
            for i in range(n):
                take(i, f"{int(sts[i]):02d}:{keys[i]}", "first_year")
        else:
            for i in range(n):                                   # 1 exact
                u = key_last.get((sts[i], keys[i]))
                if u is not None and reg[u][LAST] == y - 1:
                    take(i, u, "exact")
            if y == FIRST_SNBI:                                  # 2, 3 SNBI rules
                nz_prev, cur_nz = {}, {}
                for u, r in reg.items():
                    if r[LAST] == y - 1:
                        nz_prev.setdefault((r[ST], nz(r[KEY])), []).append(u)
                for st, k in zip(sts, keys):
                    cur_nz[(st, nz(k))] = cur_nz.get((st, nz(k)), 0) + 1
                for i in range(n):
                    if uid[i] is not None:
                        continue
                    st, k, pid = sts[i], keys[i], pids[i]
                    c = nz_prev.get((st, nz(k)), [])
                    if len(c) == 1 and cur_nz[(st, nz(k))] == 1 and c[0] not in used:
                        take(i, c[0], "leading_zeros")
                        continue
                    if isinstance(pid, str) and pid:
                        u = key_last.get((st, pid))
                        if u is None or reg[u][LAST] != y - 1:
                            c = nz_prev.get((st, nz(pid)), [])
                            u = c[0] if len(c) == 1 else None
                        if u is not None and u not in used:
                            take(i, u, "previous_id")
            for i in range(n):                                   # 4 same number after a gap
                if uid[i] is not None:
                    continue
                u = key_last.get((sts[i], keys[i]))
                if u is None or u in used:
                    continue
                r = reg[u]
                near = ok(lats[i]) and r[LAT] is not None and dist_m(lats[i], lons[i], r[LAT], r[LON]) <= 500
                same_built = ok(r[BUILT]) and ok(ybs[i]) and abs(r[BUILT] - ybs[i]) <= 1
                if y - r[LAST] <= LOOKBACK + 1 or near or same_built:
                    take(i, u, "exact_gap")
            grid = {}                                            # 5, 6 location
            for u, r in reg.items():
                if r[LAST] >= y - LOOKBACK and u not in used and r[LAT] is not None and r[LOCY] >= y - LOOKBACK:
                    grid.setdefault((r[ST], round(r[LAT], 2), round(r[LON], 2)), []).append(u)
            cand = {}
            for i in range(n):
                if uid[i] is not None or not ok(lats[i]):
                    continue
                hits = set()
                for dla in (-0.01, 0, 0.01):
                    for dlo in (-0.01, 0, 0.01):
                        for u in grid.get((sts[i], round(lats[i] + dla, 2), round(lons[i] + dlo, 2)), ()):
                            r = reg[u]
                            if dist_m(lats[i], lons[i], r[LAT], r[LON]) <= RADIUS_M and similar(r, ybs[i], lens[i]):
                                hits.add(u)
                if len(hits) == 1:
                    cand[i] = hits.pop()
            taken = {}
            for u in cand.values():
                taken[u] = taken.get(u, 0) + 1
            for i, u in cand.items():
                if taken[u] == 1:
                    r = reg[u]
                    take(i, u, "location" if (r[LAST] == y - 1 and r[LOCY] == y - 1) else "location_lookback")
            fresh = {}                                           # 7 new
            for i in range(n):
                if uid[i] is not None:
                    continue
                k2 = (sts[i], keys[i])
                u = fresh.get(k2)
                if u is None:
                    u = f"{int(sts[i]):02d}:{keys[i]}"
                    if u in reg:
                        u = f"{u}~{y}"
                    fresh[k2] = u
                take(i, u, "new")
        for i in range(n):                                       # update the registry
            u, r = uid[i], reg.get(uid[i])
            has_loc = ok(lats[i]) and ok(lons[i])
            if r is None:
                reg[u] = [sts[i], keys[i], y, lats[i] if has_loc else None, lons[i] if has_loc else None,
                          y if has_loc else None, ybs[i] if ok(ybs[i]) else None, lens[i] if ok(lens[i]) else None]
            else:
                r[KEY], r[LAST] = keys[i], y
                if has_loc:
                    r[LAT], r[LON], r[LOCY] = lats[i], lons[i], y
                if ok(ybs[i]):
                    r[BUILT] = ybs[i]
                if ok(lens[i]):
                    r[LEN] = lens[i]
            key_last[(sts[i], keys[i])] = u
        df["bridge_uid"] = uid
        df["link_method"] = method
        df["format_transition"] = y == FIRST_SNBI
        if y == FIRST_SNBI:
            df.loc[df.link_method != "exact", ["state_fips", "bridge_id", "previous_id", "bridge_uid", "link_method",
                                               "year_built", "lat", "lon"]].to_csv(
                os.path.join(REL, "link_log_2026.csv"), index=False)
        os.makedirs(os.path.join(REL, "panel", f"year={y}"), exist_ok=True)
        pq.write_table(pa.Table.from_pandas(df.drop(columns=["year"]), preserve_index=False),
                       os.path.join(REL, "panel", f"year={y}", "part-0.parquet"), compression="zstd")
        row = {"year": y, "records": n}
        row.update({k: int(v) for k, v in df.link_method.value_counts().items()})
        row["previous_year_bridges"] = summary[-1]["bridges"] if summary else 0
        row["previous_year_bridges_not_found"] = sum(1 for r in reg.values() if r[LAST] == y - 1)
        row["bridges"] = len(used)
        summary.append(row)
        print(json.dumps(row), flush=True)
    cols = ["year", "records", "bridges", "first_year", "exact", "leading_zeros", "previous_id", "exact_gap", "location",
            "location_lookback", "new", "previous_year_bridges", "previous_year_bridges_not_found"]
    s = pd.DataFrame(summary)
    for c in cols:
        if c not in s.columns:
            s[c] = 0
    s[cols].fillna(0).astype(int).to_csv(os.path.join(REL, "link_summary.csv"), index=False)
    json.dump({"bridges": len(reg)}, open(os.path.join(REL, "registry_size.json"), "w"))


if __name__ == "__main__":
    main()
