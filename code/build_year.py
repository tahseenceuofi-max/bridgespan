"""BridgeSpan full build: one harmonized Parquet file per NBI year.

Usage: python build_year.py ROOT YEAR [YEAR ...]
  1992-2011: FHWA comma-delimited files with named columns (decimal metric values)
  2012-2025: FHWA fixed-width files in the 1995 Coding Guide format (implied decimals)
  2026-    : FHWA SNBI JSON files, one per state
Highway bridges only: record type 1 (route on structure), NBIS-length bridge (Item 112 = Y) and
highway service on the bridge (Item 42A in 1,4,5,6,7,8), as in FHWA's highway-bridge files.
"""
import csv
import glob
import json
import os
import sys

import pyarrow as pa
import pyarrow.parquet as pq

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import nbi_parse as P  # noqa: E402

ROOT = sys.argv[1]
RAW, WORK = os.path.join(ROOT, "raw"), os.path.join(ROOT, "work")
OUTDIR = os.path.join(WORK, "panel_years")
os.makedirs(OUTDIR, exist_ok=True)
P.load_owner_map(os.path.join(WORK, "codemap.json"))
HWY_SERVICE = set("145678")
LAST_MIXED_FILE = 2009  # FHWA's files up to 2009 also hold non-highway and route-under records; 2010+ do not
RF_METHODS = set("678DEF")

COLUMNS = ["year", "source_format", "state_fips", "bridge_id", "bridge_key", "county", "lat", "lon", "coord_encoding",
           "owner", "nhs",
           "year_built", "year_reconstructed", "adt", "adt_year", "material_class", "spans_main", "max_span_ft",
           "length_ft", "deck_width_ft", "deck_area_sqft", "deck", "superstructure", "substructure", "channel",
           "culvert", "lowest_rating", "condition_class", "condition_class_reported", "posting_class",
           "routine_insp_ym", "insp_interval_months", "scour_critical", "inv_rf", "opr_rf", "rating_method",
           "material_code_snbi", "scour_code_snbi", "scour_vuln_snbi", "posting_code_snbi", "temp_codes", "previous_id", "work_code_snbi",
           "functional_class", "urban", "lanes_on", "detour_mi", "aadt_truck", "skew_deg", "design_type", "design_class",
           "deck_type", "wearing_surface", "deck_protection", "rebar_protection", "dup_id_in_year"]
FLOATS = {"lat", "lon", "max_span_ft", "length_ft", "deck_width_ft", "deck_area_sqft", "inv_rf", "opr_rf", "detour_mi"}
INTS = {"year", "state_fips", "county", "year_built", "year_reconstructed", "adt", "adt_year", "spans_main",
        "routine_insp_ym", "insp_interval_months", "scour_critical", "temp_codes", "functional_class", "lanes_on",
        "aadt_truck", "skew_deg"}
BOOLS = {"nhs", "dup_id_in_year", "urban"}
SCHEMA = pa.schema([(c, pa.float64() if c in FLOATS else pa.int64() if c in INTS else pa.bool_() if c in BOOLS
                     else pa.string()) for c in COLUMNS])


def fnum(s):
    s = (s or "").strip()
    try:
        return float(s)
    except ValueError:
        return None


def inum(s):
    v = fnum(s)
    return int(v) if v is not None and v == int(v) else None


# ---- modeling variables: Coding Guide codes expressed in SNBI terms with FHWA's Detailed Code Mapping ----
FC_CG = {"01": 1, "02": 3, "06": 4, "07": 5, "08": 5, "09": 7, "11": 1, "12": 2, "14": 3, "16": 4, "17": 5, "19": 7}
DESIGN_CG = {"00": "X-T", "01": "S-T", "02": "GB-T", "03": "G09", "04": "GT-T", "05": "BM-T", "06": "BS-T", "07": "F-T",
             "08": "S-T", "09": "T01", "10": "T-T", "11": "AD-T", "12": "AT-T", "13": "L01", "14": "L-T", "15": "M01",
             "16": "M02", "17": "M03", "19": "C-T", "20": "Z-T", "21": "B04", "22": "GC-T"}
DESIGN_LETTER = {"S": "slab", "G": "girder", "B": "box_girder", "F": "frame", "T": "truss", "A": "arch", "L": "cable",
                 "M": "movable", "P": "culvert", "C": "culvert"}
DECK_CG = {"1": "concrete_cip", "2": "concrete_precast", "3": "steel", "4": "steel", "5": "steel", "6": "steel",
           "7": "aluminum", "8": "timber", "9": "other", "N": "none"}
DECK_SNBI = {"0": "none", "CR-T": "concrete_cip", "C01": "concrete_cip", "C04": "concrete_cip", "CP-T": "concrete_precast",
             "C02": "concrete_precast", "C03": "concrete_precast", "C05": "concrete_precast", "A01": "aluminum"}
WEAR_CG = {"0": "none", "1": "concrete_monolithic", "2": "concrete_overlay", "3": "concrete_overlay",
           "4": "concrete_overlay", "5": "polymer", "6": "bituminous", "7": "timber", "8": "gravel", "9": "other"}
REBAR_CG = {"0": "none", "6": "none", "7": "none", "1": "epoxy", "2": "galvanized", "3": "other_coating", "4": "cathodic",
            "8": "other", "9": "other"}


def design_class(code, culvert):
    if culvert:
        return "culvert"
    if not code:
        return None
    return DESIGN_LETTER.get(code[0], "other")


def deck_snbi(code):
    c = (code or "").strip().upper()
    if not c or c == "U":
        return None
    if c in DECK_SNBI:
        return DECK_SNBI[c]
    return {"S": "steel", "T": "timber"}.get(c[0], "other")


def wear_snbi(code):
    c = (code or "").strip().upper()
    if not c or c == "U":
        return None
    if c == "0":
        return "none"
    if c == "C01":
        return "concrete_monolithic"
    return {"C": "concrete_overlay", "P": "polymer", "B": "bituminous", "T": "timber", "E": "gravel"}.get(c[0], "other")


def protect_snbi(code):
    c = (code or "").strip().upper()
    if not c or c == "U":
        return None
    if c == "0":
        return "none"
    return {"M": "membrane", "A": "admixture", "C": "coating"}.get(c[0], "other")


def rebar_snbi(code):
    c = (code or "").strip().upper()
    if not c or c == "U":
        return None
    if c == "0":
        return "none"
    if c == "C01":
        return "epoxy"
    if c == "C02":
        return "galvanized"
    return {"C": "other_coating", "S": "cathodic", "R": "corrosion_resistant_bar"}.get(c[0], "other")


def cg_model_vars(it):
    fc = it["26"].strip().zfill(2) if it["26"].strip() else ""
    adt, pct = inum(it["29"]), inum(it["109"])
    det = inum(it["19"])
    d43 = it["43B"].strip().zfill(2) if it["43B"].strip() else ""
    dcode = DESIGN_CG.get(d43)
    i107, a, b, c = (it[k].strip().upper() for k in ("107", "108A", "108B", "108C"))
    nodeck = i107 == "N"
    if nodeck or not b:
        prot = None
    elif b in ("1", "2", "3", "8", "9"):
        prot = "membrane"
    elif b == "0":
        prot = "admixture" if c in ("6", "7") else "none"
    else:
        prot = None
    return {
        "functional_class": FC_CG.get(fc), "urban": (fc >= "11") if fc in FC_CG else None,
        "lanes_on": inum(it["28A"]),
        "detour_mi": None if det is None else (999.0 if det == 199 else float(round(det * 0.621371))),
        "aadt_truck": int(round(adt * pct / 100.0)) if (adt is not None and pct is not None) else None,
        "skew_deg": inum(it["34"]), "design_type": dcode, "design_class": design_class(dcode, d43 == "19"),
        "deck_type": DECK_CG.get(i107), "wearing_surface": None if nodeck else WEAR_CG.get(a),
        "deck_protection": prot, "rebar_protection": None if nodeck else REBAR_CG.get(c),
    }


def computed_class(r):
    """23 CFR 490 Subpart D: Good if the lowest of Items 58, 59, 60, 62 is >= 7, Poor if <= 4, else Fair."""
    vals = [int(r[k]) for k in ("deck", "superstructure", "substructure", "culvert") if r.get(k) and r[k].isdigit()]
    if not vals:
        return None, None
    low = min(vals)
    return ("G" if low >= 7 else "P" if low <= 4 else "F"), str(low)


def insp_ym(raw, year):
    s = (raw or "").strip()
    if not s.isdigit() or len(s) not in (3, 4):
        return None
    s = s.zfill(4)
    mm, yy = int(s[:2]), int(s[2:])
    if not 1 <= mm <= 12:
        return None
    yyyy = (year // 100) * 100 + yy
    if yyyy > year + 1:  # two-digit year: the latest century that is not after the file year
        yyyy -= 100
    return yyyy * 100 + mm


def from_items(it, year):
    """it: dict of Coding Guide items in natural units (lengths m, ratings metric tons)."""
    st = inum(it["1"][:2])
    lat = lon = None  # decoded per state-year in build(): some states code decimal degrees in Items 16/17
    length_m, width_m, appr_m = it["49"], it["52"], it["32"]
    w = width_m if width_m else appr_m
    m63, m65 = it["63"].strip().upper(), it["65"].strip().upper()
    r = {
        "year": year, "source_format": "CG", "state_fips": st, "bridge_id": it["8"].strip(),
        "bridge_key": it["8"].strip(), "county": inum(it["3"]), "lat": lat, "lon": lon,
        "owner": P.OWNER_MAP.get(it["22"].strip().zfill(2), it["22"].strip() or None),
        "nhs": {"1": True, "0": False}.get(it["104"].strip()),
        "year_built": inum(it["27"]), "year_reconstructed": (inum(it["106"]) or None),
        "adt": inum(it["29"]), "adt_year": inum(it["30"]),
        "material_class": P.CG_MATERIAL.get(it["43A"].strip()),
        "spans_main": inum(it["45"]),
        "max_span_ft": round(it["48"] * P.M_TO_FT, 1) if it["48"] is not None else None,
        "length_ft": round(length_m * P.M_TO_FT, 1) if length_m is not None else None,
        "deck_width_ft": round(width_m * P.M_TO_FT, 1) if width_m else None,
        "deck_area_sqft": round(length_m * w * P.M2_TO_FT2, 1) if (length_m is not None and w) else None,
        "deck": P.rating(it["58"]), "superstructure": P.rating(it["59"]), "substructure": P.rating(it["60"]),
        "channel": P.rating(it["61"]), "culvert": P.rating(it["62"]),
        "posting_class": P.CG_POSTING.get(it["41"].strip().upper()),
        "routine_insp_ym": insp_ym(it["90"], year), "insp_interval_months": inum(it["91"]),
        "scour_critical": P.cg_scour_critical(it["113"]),
        "inv_rf": round(it["66"] / (32.4 if m65 in RF_METHODS else 32.67), 2) if it["66"] is not None else None,
        "opr_rf": round(it["64"] / (32.4 if m63 in RF_METHODS else 32.67), 2) if it["64"] is not None else None,
        "rating_method": m65 or None,
        "condition_class_reported": it.get("CAT10", "").strip().upper() or None,
        "material_code_snbi": None, "scour_code_snbi": None, "scour_vuln_snbi": None, "posting_code_snbi": None,
        "temp_codes": 0,
    }
    r.update(cg_model_vars(it))
    r["condition_class"], r["lowest_rating"] = computed_class(r)
    r["_raw"] = (it["16"].strip(), it["17"].strip())
    return r


def is_highway_bridge(it):
    return it["5A"].strip() == "1" and it["112"].strip().upper() == "Y" and it["42A"].strip() in HWY_SERVICE


CSV_COLS = {"1": "STATE_CODE_001", "8": "STRUCTURE_NUMBER_008", "5A": "RECORD_TYPE_005A", "42A": "SERVICE_ON_042A",
            "112": "BRIDGE_LEN_IND_112", "3": "COUNTY_CODE_003",
            "26": "FUNCTIONAL_CLASS_026", "28A": "TRAFFIC_LANES_ON_028A", "19": "DETOUR_KILOS_019",
            "109": "PERCENT_ADT_TRUCK_109", "34": "DEGREES_SKEW_034", "43B": "STRUCTURE_TYPE_043B",
            "107": "DECK_STRUCTURE_TYPE_107", "108A": "SURFACE_TYPE_108A", "108B": "MEMBRANE_TYPE_108B",
            "108C": "DECK_PROTECTION_108C", "16": "LAT_016", "17": "LONG_017", "22": "OWNER_022",
            "104": "HIGHWAY_SYSTEM_104", "27": "YEAR_BUILT_027", "106": "YEAR_RECONSTRUCTED_106", "29": "ADT_029",
            "30": "YEAR_ADT_030", "43A": "STRUCTURE_KIND_043A", "45": "MAIN_UNIT_SPANS_045", "48": "MAX_SPAN_LEN_MT_048",
            "49": "STRUCTURE_LEN_MT_049", "52": "DECK_WIDTH_MT_052", "32": "APPR_WIDTH_MT_032", "58": "DECK_COND_058",
            "59": "SUPERSTRUCTURE_COND_059", "60": "SUBSTRUCTURE_COND_060", "61": "CHANNEL_COND_061",
            "62": "CULVERT_COND_062", "41": "OPEN_CLOSED_POSTED_041", "90": "DATE_OF_INSPECT_090",
            "91": "INSPECT_FREQ_MONTHS_091", "113": "SCOUR_CRITICAL_113", "63": "OPR_RATING_METH_063",
            "64": "OPERATING_RATING_064", "65": "INV_RATING_METH_065", "66": "INVENTORY_RATING_066"}
DECIMAL_ITEMS = {"48", "49", "52", "32", "64", "66"}
IMPLIED = {"48": 0.1, "49": 0.1, "52": 0.1, "32": 0.1, "64": 0.1, "66": 0.1}


QUOTED_W = {"FEATURES_DESC_006A": 24, "FACILITY_CARRIED_007": 18, "LOCATION_009": 25}


def split_csv_line(line, hdr):
    """FHWA's 1992-2011 files quote three fixed-width text fields with apostrophes but do not escape
    apostrophes inside them (e.g. 'OLD NAT''), which breaks a standard CSV reader on a few rows.
    One record is one line, so parse per line and fall back to the known field widths."""
    f = next(csv.reader([line], quotechar="'"))
    if len(f) == len(hdr):
        return f
    out, pos = [], 0
    for col in hdr:
        w = QUOTED_W.get(col)
        if w and pos < len(line) and line[pos] == "'":
            out.append(line[pos + 1:pos + 1 + w])
            pos += w + 2
            if pos < len(line) and line[pos] != ",":
                return None
            pos += 1
        else:
            j = line.find(",", pos)
            j = len(line) if j == -1 else j
            out.append(line[pos:j])
            pos = j + 1
    return out if pos >= len(line) else None


def rows_csv(path, year, log):
    with open(path, encoding="latin-1", newline="") as fh:
        hdr = next(csv.reader([fh.readline().rstrip("\r\n")]))
        idx = {c: i for i, c in enumerate(hdr)}
        for line in fh:
            line = line.rstrip("\r\n")
            if not line.strip():
                continue
            log["lines"] += 1
            f = split_csv_line(line, hdr)
            if f is None:
                log["unparseable_rows"] += 1
                continue
            if len(next(csv.reader([line], quotechar="'"))) != len(hdr):
                log["repaired_rows"] += 1
            it = {k: (f[idx[c]] if c in idx else "") for k, c in CSV_COLS.items()}
            if year <= LAST_MIXED_FILE and not is_highway_bridge(it):
                log["not_highway_bridge"] += 1
                continue
            sc = it["1"].strip()
            it["1"] = sc if len(sc) == 3 else sc.zfill(2) + "0"  # CSV files carry the 2-digit FIPS code
            for k in DECIMAL_ITEMS:
                it[k] = fnum(it[k])
            yield from_items(it, year)


def rows_fixed(path, year, log):
    with open(path, encoding="latin-1") as fh:
        for line in fh:
            line = line.rstrip("\r\n")
            log["lines"] += 1
            if len(line) < 400:
                log["short_lines"] += 1
                continue
            line = line.ljust(445)
            it = {k: P.field(line, k) for k in list(CSV_COLS) + (["CAT10"] if year >= 2017 else [])}
            if year <= LAST_MIXED_FILE and not is_highway_bridge(it):
                log["not_highway_bridge"] += 1
                continue
            for k in DECIMAL_ITEMS:
                it[k] = P.num(it[k], IMPLIED[k])
            yield from_items(it, year)


def rows_snbi(year, log):
    for path in sorted(glob.glob(os.path.join(RAW, "snbi_all", str(year), "*.json"))):
        for rec in json.load(open(path, encoding="utf-8")):
            b = P.parse_snbi_record(rec, year)
            feats = rec.get("Features") or []
            h01 = next((f for f in feats if str(f.get("BF01", "")).upper() == "H01"), {}) or {}
            spans = rec.get("SpanSets") or []
            main = next((s for s in spans if str(s.get("BSP01", "")).upper() in ("M01", "C01")), spans[0] if spans else {}) or {}
            posts = rec.get("PostingStatuses") or []
            post = max(posts, key=lambda p: str(p.get("BPS02", ""))) if posts else {}
            temp = sum(1 for v in rec.values() if isinstance(v, str) and v.endswith("-T"))
            temp += sum(1 for v in main.values() if isinstance(v, str) and v.endswith("-T"))
            r = {
                "year": year, "source_format": "SNBI", "state_fips": b["state_fips"], "bridge_id": b["bridge_id"],
                "bridge_key": b["bridge_id"], "county": inum(str(rec.get("BL02", ""))), "lat": b["lat"], "lon": b["lon"],
                "owner": b["owner"], "nhs": {"Y": True, "N": False}.get(str(h01.get("BH03", "")).upper()),
                "year_built": b["year_built"], "year_reconstructed": b["year_reconstructed"],
                "adt": b["adt"], "adt_year": b["adt_year"], "material_class": b["material_class"],
                "spans_main": main.get("BSP02"), "max_span_ft": rec.get("BG03"),
                "length_ft": b["length_ft"], "deck_width_ft": rec.get("BG05"), "deck_area_sqft": b["deck_area_sqft"],
                "deck": b["deck"], "superstructure": b["superstructure"], "substructure": b["substructure"],
                "channel": b["channel"], "culvert": b["culvert"], "posting_class": b["posting_class"],
                "routine_insp_ym": b["routine_insp_ym"], "insp_interval_months": b["insp_interval_months"],
                "scour_critical": b["scour_critical"], "inv_rf": b["inv_rf"], "opr_rf": b["opr_rf"],
                "rating_method": rec.get("BLR04"), "condition_class_reported": b["condition_class"],
                "material_code_snbi": main.get("BSP04"), "scour_code_snbi": rec.get("BC11"),
                "scour_vuln_snbi": rec.get("BAP03"), "posting_code_snbi": post.get("BPS01"), "temp_codes": temp,
                "previous_id": (str(rec.get("BID03")).strip() if str(rec.get("BID03") or "").strip().strip("0") else None),
                "work_code_snbi": b["work_code_snbi"],
            }
            fc = str(h01.get("BH01") or "").strip().upper()
            ub = str(h01.get("BH02") or "").strip().upper()
            dcode = str(main.get("BSP06") or "").strip().upper() or None
            r.update({
                "functional_class": {"1": 1, "2": 2, "3": 3, "4": 4, "5": 5, "6": 5, "C-T": 5, "7": 7}.get(fc),
                "urban": (ub != "99999") if ub else None, "lanes_on": h01.get("BH08"), "detour_mi": h01.get("BH17"),
                "aadt_truck": h01.get("BH10"), "skew_deg": rec.get("BG11"), "design_type": dcode,
                "design_class": design_class(dcode, str(main.get("BSP01") or "").upper().startswith("C")),
                "deck_type": deck_snbi(main.get("BSP09")), "wearing_surface": wear_snbi(main.get("BSP10")),
                "deck_protection": protect_snbi(main.get("BSP11")), "rebar_protection": rebar_snbi(main.get("BSP12")),
            })
            r["condition_class"], r["lowest_rating"] = computed_class(r)
            yield r


def clean(c, log):
    """Null physically impossible values (logged), keep everything else as reported."""
    y = c["year"]
    if c["year_built"] is not None and not (1700 <= c["year_built"] <= y + 1):
        log["year_built_nulled"] += 1
        c["year_built"] = None
    yr = c["year_reconstructed"]
    if yr is not None and not (1800 <= yr <= y + 1 and (c["year_built"] is None or yr >= c["year_built"])):
        log["year_reconstructed_nulled"] += 1
        c["year_reconstructed"] = None
    if c["adt_year"] is not None and not (1900 <= c["adt_year"] <= y + 1):
        c["adt_year"] = None
    return c


def dec(s, deg_digits):
    if not s.isdigit() or len(s) != deg_digits + 6 or int(s) == 0:
        return None
    return round(int(s[:deg_digits]) + int(s[deg_digits:]) / 1e6, 6)


def in_box(lat, lon):
    return (lat is not None and lon is not None and 13.0 <= lat <= 72.0
            and (-180.0 <= lon <= -64.0 or 144.0 <= lon <= 146.0))


BOXES = {int(k): v for k, v in json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                                          "state_boxes.json"))).items()}


def in_state(st, lat, lon):
    b = BOXES.get(st)
    if b is None:
        return in_box(lat, lon)
    return lat is not None and lon is not None and b[0] <= lat <= b[1] and b[2] <= lon <= b[3]


def _fix_lat(la):   # '03959136' = 039 59 13.6: three-digit degrees, one-digit hundredths dropped
    return la[1:] + "0" if len(la) == 8 and la[0] == "0" else None


def _fix_lon(lo):   # '388205860' for '088205860': a stray leading digit
    return "0" + lo[1:] if len(lo) == 9 and lo[0] not in "01" else None


def decode_coords(cols, raw, log):
    """Items 16/17 are specified as DDMMSSss / DDDMMSSss. Some state-years instead submitted decimal degrees in
    the same digits (34910600 = 34.9106), and a few carry shifted or stray digits. Each state-year gets a
    primary encoding: decimal if more than 30% of its non-empty latitudes are impossible as DMS (minutes or
    seconds >= 60), else DMS. Each record is decoded with the primary encoding, then, if the point falls outside
    its state's bounding box (from the 2025 file), with the other encoding and two digit repairs. The first
    decoding inside the box is kept and labelled in coord_encoding; records with none are set to null."""
    by_state = {}
    for i, rr in enumerate(raw):
        if rr is None:
            continue
        d = by_state.setdefault(cols["state_fips"][i], [0, 0])
        la = rr[0]
        if la.isdigit() and len(la) == 8 and int(la) > 0:
            d[0] += 1
            if int(la[2:4]) >= 60 or int(la[4:6]) >= 60:
                d[1] += 1
    decimal_states = {st for st, (n, bad) in by_state.items() if n and bad / n > 0.30}
    log["decimal_degree_states"] = sorted(int(s) for s in decimal_states if s is not None)
    log["coords_repaired"] = 0
    for i, rr in enumerate(raw):
        st = cols["state_fips"][i]
        if rr is None:  # SNBI: decimal degrees already
            ok = cols["lat"][i] is not None and in_state(st, cols["lat"][i], cols["lon"][i])
            if cols["lat"][i] is not None and not ok:
                log["coords_nulled"] += 1
                cols["lat"][i] = cols["lon"][i] = None
            cols["coord_encoding"][i] = "decimal" if ok else None
            continue
        la, lo = rr
        if not (la.strip("0") or lo.strip("0")):
            cols["lat"][i] = cols["lon"][i] = cols["coord_encoding"][i] = None
            continue
        prim = "decimal" if st in decimal_states else "dms"
        alt = "dms" if prim == "decimal" else "decimal"
        tries = [(prim, la, lo), (alt, la, lo)]
        fl, fo = _fix_lat(la), _fix_lon(lo)
        if fl:  # three-digit-degree latitudes are a DMS layout, so this repair is tried as DMS only
            tries.append(("dms_repaired", fl, lo))
            if fo:
                tries.append(("dms_repaired", fl, fo))
        if fo:
            tries += [(prim + "_repaired", la, fo), (alt + "_repaired", la, fo)]
        found = None
        for enc, a, b in tries:
            f = dec if enc.startswith("decimal") else P.dms
            lat, lon = f(a, 2), f(b, 3)
            if lat is None or lon is None:
                continue
            if st not in (64, 66, 68, 69, 70):
                lon = -lon
            if st == 60:
                lat = -lat
            if in_state(st, lat, lon):
                found = (lat, lon, enc)
                break
        if found is None:
            log["coords_nulled"] += 1
            cols["lat"][i] = cols["lon"][i] = cols["coord_encoding"][i] = None
        else:
            if found[2].endswith("_repaired") or found[2] != prim:
                log["coords_repaired"] += 1
            cols["lat"][i], cols["lon"][i], cols["coord_encoding"][i] = found


def coerce(r):
    out = {}
    for c in COLUMNS:
        v = r.get(c)
        if v is None:
            out[c] = None
        elif c in FLOATS:
            out[c] = float(v) if isinstance(v, (int, float)) else fnum(str(v))
        elif c in INTS:
            out[c] = int(v) if isinstance(v, (int, float)) and v == int(v) else inum(str(v))
        elif c in BOOLS:
            out[c] = bool(v)
        else:
            out[c] = str(v)
    return out


def build(year, snbi=False):
    snbi = snbi or year >= 2026
    out = os.path.join(OUTDIR, f"{year}_snbi.parquet" if (snbi and year < 2026) else f"{year}.parquet")
    log = {"year": year, "lines": 0, "repaired_rows": 0, "unparseable_rows": 0, "not_highway_bridge": 0, "short_lines": 0,
           "exact_duplicates": 0, "coords_nulled": 0, "year_built_nulled": 0, "year_reconstructed_nulled": 0}
    if snbi:
        rows = rows_snbi(year, log)
    else:
        path = os.path.join(RAW, "cg_txt", f"{year}.txt")
        with open(path, encoding="latin-1") as fh:
            head = fh.readline()
        rows = rows_csv(path, year, log) if head.startswith("STATE_CODE_001") else rows_fixed(path, year, log)
    seen = set()
    cols = {c: [] for c in COLUMNS}
    raw = []
    for r in rows:
        rr = r.pop("_raw", None)
        c = clean(coerce(r), log)
        sig = hash(tuple(c.values()) + (rr,))
        if sig in seen:
            log["exact_duplicates"] += 1
            continue
        seen.add(sig)
        for k in COLUMNS[:-1]:
            cols[k].append(c[k])
        raw.append(rr)
    decode_coords(cols, raw, log)
    keys = {}
    for k in zip(cols["state_fips"], cols["bridge_key"]):
        keys[k] = keys.get(k, 0) + 1
    cols["dup_id_in_year"] = [keys[k] > 1 for k in zip(cols["state_fips"], cols["bridge_key"])]
    log["records"] = len(cols["year"])
    log["duplicate_keys"] = sum(1 for v in keys.values() if v > 1)
    table = pa.Table.from_pydict(cols, schema=SCHEMA)
    pq.write_table(table, out, compression="zstd")
    json.dump(log, open(out.replace(".parquet", ".log.json"), "w"))
    print(json.dumps(log), flush=True)


if __name__ == "__main__":
    snbi_flag = "--snbi" in sys.argv
    for y in [a for a in sys.argv[2:] if not a.startswith("--")]:
        y = int(y)
        name = f"{y}_snbi.parquet" if (snbi_flag and y < 2026) else f"{y}.parquet"
        if os.path.exists(os.path.join(OUTDIR, name)) and "--force" not in sys.argv:
            continue
        build(y, snbi_flag)
