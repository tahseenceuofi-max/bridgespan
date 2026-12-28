"""BridgeSpan parsers: NBI Coding Guide fixed-width records and SNBI JSON records -> one harmonized row per bridge.

Harmonized variables (pilot set). Units follow the SNBI (US customary).
  state_fips, bridge_id (as submitted, spaces trimmed), bridge_key (leading zeros also trimmed),
  lat, lon (decimal degrees), year_built, year_reconstructed, owner (SNBI code), adt, adt_year,
  material_class (CR, S, CP, T, M, AI, X), deck, superstructure, substructure, culvert, channel (0-9 or N),
  condition_class (G/F/P), lowest_rating, length_ft, deck_area_sqft, posting_class (OPEN/POSTED/CLOSED/OTHER),
  routine_insp_ym (YYYYMM), insp_interval_months, scour_critical (1/0/None), inv_rf, opr_rf.
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
LAYOUT = json.load(open(os.path.join(HERE, "cg_layout_2025.json")))
M_TO_FT = 3.280839895
M2_TO_FT2 = 10.763910417

# Coding Guide item 22 owner -> SNBI B.CL.01 (filled from FHWA's Detailed Code Mapping at run time)
OWNER_MAP = {}

# Material classes common to both formats (FHWA code map B.SP.04 groups CG 43A values into these)
CG_MATERIAL = {"0": "X", "1": "CR", "2": "CR", "3": "S", "4": "S", "5": "CP", "6": "CP", "7": "T", "8": "M", "9": "AI"}
SNBI_MATERIAL_PREFIX = [("CP", "CP"), ("CR", "CR"), ("AI", "AI"), ("X", "X"), ("S", "S"), ("T", "T"), ("M", "M")]
SNBI_MATERIAL_CODE = {"C01": "CR", "C02": "CR", "CX": "CR", "C03": "CP", "C04": "CP", "C05": "CP",
                      "A01": "AI", "I01": "AI", "I02": "AI"}

# Load posting: CG item 41 and SNBI B.PS.01 -> common class
CG_POSTING = {"A": "OPEN", "D": "OPEN", "E": "OPEN", "B": "POSTING_NEEDED", "P": "POSTED", "R": "POSTED",
              "K": "CLOSED", "G": "NOT_OPEN"}


def snbi_posting(code):
    if not code:
        return None
    c = code.upper()
    if c in ("PO", "SO", "TO"):
        return "OPEN"
    if c == "C":
        return "CLOSED"
    if c == "N":
        return "NOT_OPEN"
    if c in ("PA", "PD", "PM", "TA", "TD", "TM", "SA", "SD", "SM", "PA-T"):
        return "POSTING_NEEDED"
    if c in ("PP", "TP", "SP", "PR", "TR", "SR", "PP-T", "PR-T"):
        return "POSTED"
    return "OTHER"


def snbi_material(code):
    if not code:
        return None
    c = code.upper()
    if c.endswith("-T"):
        c = c[:-2]
    if c in SNBI_MATERIAL_CODE:
        return SNBI_MATERIAL_CODE[c]
    for p, cls in SNBI_MATERIAL_PREFIX:
        if c.startswith(p):
            return cls
    return "X"


def field(line, item):
    f = LAYOUT[item]
    return line[f["start"] - 1:f["end"]]


def num(s, scale=1.0):
    s = s.strip()
    if not s or not s.lstrip("-").isdigit():
        return None
    return int(s) * scale


def rating(s):
    s = s.strip().upper()
    return s if s and (s.isdigit() or s == "N") else None


def dms(s, deg_digits):
    s = s.strip()
    if not s.isdigit() or len(s) != deg_digits + 6 or int(s) == 0:
        return None  # Items 16/17 are fixed DDMMSSss / DDDMMSSss; anything else is malformed
    d = int(s[:deg_digits]); m = int(s[deg_digits:deg_digits + 2]); sec = int(s[deg_digits + 2:]) / 100.0
    if m >= 60 or sec >= 60:
        return None
    return round(d + m / 60.0 + sec / 3600.0, 6)


def key(bid):
    b = (bid or "").strip()
    return b.lstrip("0") or "0"


def cg_scour_critical(v):
    v = (v or "").strip().upper()
    if v in ("0", "1", "2", "3"):
        return 1
    if v in ("4", "5", "7", "8", "9", "N"):
        return 0
    return None  # U, T, 6, blank: not assessed or unknown


def snbi_scour_critical(bc11, bap03):
    a = (bap03 or "").upper()
    if a in ("C", "D", "CD-T"):
        return 1
    if a in ("A", "B", "E", "AB-T", "BCE-T"):
        return 0
    c = (bc11 or "").upper()
    if c in ("N",):
        return 0
    return None


def parse_cg_line(line, year):
    st = num(field(line, "1")[:2])  # 3-digit code = 2-digit FIPS + FHWA region digit
    lat = dms(field(line, "16"), 2)
    lon = dms(field(line, "17"), 3)
    if lon is not None and st not in (64, 66, 68, 69, 70):
        lon = -lon
    if lat is not None and st == 60:
        lat = -lat
    yr_rec = num(field(line, "106"))
    insp = field(line, "90").strip()
    insp_ym = None
    if insp.isdigit() and len(insp) == 4:
        mm, yy = int(insp[:2]), int(insp[2:])
        yyyy = 2000 + yy if yy <= (year % 100) else 1900 + yy
        insp_ym = yyyy * 100 + mm
    length_m = num(field(line, "49"), 0.1)
    width_m = num(field(line, "52"), 0.1)
    if not width_m:
        width_m = num(field(line, "32"), 0.1)  # FHWA crosswalk B.G.16: Item 49 x Item 52, else Item 49 x Item 32
    area = length_m * width_m if (length_m is not None and width_m is not None) else None
    inv_method = field(line, "65").strip().upper()
    opr_method = field(line, "63").strip().upper()
    inv_t = num(field(line, "66"), 0.1)
    opr_t = num(field(line, "64"), 0.1)
    rf_methods = set("678DEF")
    return {
        "year": year, "fmt": "CG", "state_fips": st, "bridge_id": field(line, "8").strip(),
        "bridge_key": key(field(line, "8")),
        "lat": lat, "lon": lon,
        "year_built": num(field(line, "27")),
        "year_reconstructed": yr_rec if yr_rec else None,
        "owner": OWNER_MAP.get(field(line, "22").strip(), field(line, "22").strip() or None),
        "adt": num(field(line, "29")), "adt_year": num(field(line, "30")),
        "material_class": CG_MATERIAL.get(field(line, "43A").strip()),
        "deck": rating(field(line, "58")), "superstructure": rating(field(line, "59")),
        "substructure": rating(field(line, "60")), "channel": rating(field(line, "61")),
        "culvert": rating(field(line, "62")),
        "condition_class": field(line, "CAT10").strip().upper() or None,
        "lowest_rating": rating(field(line, "CAT23")),
        "length_ft": round(length_m * M_TO_FT, 1) if length_m is not None else None,
        "deck_area_sqft": round(area * M2_TO_FT2, 1) if area is not None else None,
        "posting_class": CG_POSTING.get(field(line, "41").strip().upper()),
        "routine_insp_ym": insp_ym,
        "insp_interval_months": num(field(line, "91")),
        "scour_critical": cg_scour_critical(field(line, "113")),
        # Rating factors (FHWA crosswalk B.LR.05/06): Items 64/66 are metric tons x10; divide by 32.4 for
        # rating-factor methods (6,7,8,D,E,F) and by 32.67 otherwise.
        "inv_rf": round(inv_t / (32.4 if inv_method in rf_methods else 32.67), 2) if inv_t is not None else None,
        "opr_rf": round(opr_t / (32.4 if opr_method in rf_methods else 32.67), 2) if opr_t is not None else None,
        "rf_method_cg": (inv_method in rf_methods) or (opr_method in rf_methods),
    }


def parse_cg_file(path, year):
    rows = []
    with open(path, "r", encoding="latin-1") as fh:
        for line in fh:
            line = line.rstrip("\r\n")
            if len(line) < 300:
                continue
            rows.append(parse_cg_line(line.ljust(445), year))
    return rows


def _ym(datestr):
    d = str(datestr or "")
    return int(d[:6]) if len(d) >= 6 and d[:6].isdigit() else None


def parse_snbi_record(r, year):
    feats = r.get("Features") or []
    h01 = next((f for f in feats if str(f.get("BF01", "")).upper() == "H01"), None)
    spans = r.get("SpanSets") or []
    main = next((s for s in spans if str(s.get("BSP01", "")).upper() in ("M01", "C01")), spans[0] if spans else None)
    insps = r.get("Inspections") or []
    # latest routine inspection (B.IE.01 = 2); if a bridge has none, its initial (1) or in-depth (6) inspection:
    # several states report in-depth inspections on a routine interval in place of routine ones
    routine = ([i for i in insps if str(i.get("BIE01")) == "2"] or [i for i in insps if str(i.get("BIE01")) == "1"]
               or [i for i in insps if str(i.get("BIE01")) == "6"])
    routine = max(routine, key=lambda i: str(i.get("BIE02", ""))) if routine else None
    posts = r.get("PostingStatuses") or []
    post = max(posts, key=lambda p: str(p.get("BPS02", ""))) if posts else None
    # B.W.03 = "0" is a yearly statement that no work was done; every other event is reported work
    works = [w for w in (r.get("Works") or []) if isinstance(w.get("BW02"), int) and w.get("BW02") > 0
             and str(w.get("BW03")).strip() != "0"]
    last_work = max(works, key=lambda w: w["BW02"]) if works else None
    lat, lon = r.get("BL05"), r.get("BL06")
    return {
        "year": year, "fmt": "SNBI", "state_fips": r.get("BL01"), "bridge_id": str(r.get("BID01") or "").strip(),
        "bridge_key": key(str(r.get("BID01") or "")),
        "lat": float(lat) if lat not in (None, "") else None, "lon": float(lon) if lon not in (None, "") else None,
        "year_built": r.get("BW01"),
        "year_reconstructed": max(w["BW02"] for w in works) if works else None,
        "owner": r.get("BCL01"),
        "adt": h01.get("BH09") if h01 else None, "adt_year": h01.get("BH11") if h01 else None,
        "material_class": snbi_material(main.get("BSP04")) if main else None,
        "deck": rating(str(r.get("BC01") or "")), "superstructure": rating(str(r.get("BC02") or "")),
        "substructure": rating(str(r.get("BC03") or "")), "channel": rating(str(r.get("BC09") or "")),
        "culvert": rating(str(r.get("BC04") or "")),
        "condition_class": (str(r.get("BC12") or "").upper() or None),
        "lowest_rating": rating(str(r.get("BC13") or "")),
        "length_ft": r.get("BG02"), "deck_area_sqft": r.get("BG16"),
        "posting_class": snbi_posting(post.get("BPS01")) if post else None,
        "routine_insp_ym": _ym(routine.get("BIE02")) if routine else None,
        "insp_interval_months": routine.get("BIE05") if routine else None,
        "scour_critical": snbi_scour_critical(r.get("BC11"), r.get("BAP03")),
        "inv_rf": r.get("BLR05"), "opr_rf": r.get("BLR06"),
        "rf_method_cg": None,
        "work_code_snbi": (str(last_work.get("BW03")).strip() if last_work and last_work.get("BW03") is not None else None),
    }


def parse_snbi_file(path, year):
    data = json.load(open(path, encoding="utf-8"))
    return [parse_snbi_record(r, year) for r in data]


def load_owner_map(codemap_path):
    cm = json.load(open(codemap_path))
    for t in cm:
        if t["item"].startswith("B.CL.01") and t["part"] == "mapping":
            for row in t["rows"][1:]:
                if len(row) >= 3:
                    for v in row[1].replace(" ", "").split(","):
                        OWNER_MAP[v] = row[2]
