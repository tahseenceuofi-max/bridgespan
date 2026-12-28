"""Parse FHWA's published NBI tables (Deficient Bridges by Highway System 1992-2017; Bridge Condition by
Highway System 2009-2026) into work/fhwa_totals.json: {year: {state: {...}}} for the 'All Bridges' table."""
import glob, html, json, os, re, sys
root = sys.argv[1]
out = {}
def cells(r):
    return [html.unescape(re.sub(r"<[^>]+>", "", c)).strip() for c in re.findall(r"<t[hd][^>]*>(.*?)</t[hd]>", r, re.S)]
def n(s):
    s = s.replace(",", "")
    return int(s) if s.lstrip("-").isdigit() else None
for f in sorted(glob.glob(os.path.join(root, "web", "fhwa_tables", "*.cfm"))):
    b = os.path.basename(f)
    yy = int(re.findall(r"(\d\d)\.cfm", b)[0]); year = 1900 + yy if yy >= 90 else 2000 + yy
    kind = "def" if b.startswith("defbr") else "cond"
    t = open(f, encoding="latin-1").read()
    rows = [cells(r) for r in re.findall(r"<tr[^>]*>(.*?)</tr>", t, re.S)]
    tab = {}
    for c in rows:
        if not c or c[0] in ("State", "All") or len(c) < 4:
            continue
        st = c[0].upper()
        if st in tab:  # second table on the page (NHS); stop at the first TOTALS
            continue
        if kind == "def":
            tab[st] = {"bridges": n(c[1]), "sd": n(c[2]), "fo": n(c[3]), "area_m2": n(c[5]) if len(c) > 5 else None}
        else:
            tab[st] = {"bridges": n(c[1]), "good": n(c[2]), "fair": n(c[3]), "poor": n(c[4]),
                       "area_sqft": n(c[5]), "good_sqft": n(c[6]), "fair_sqft": n(c[7]), "poor_sqft": n(c[8])}
        if st == "TOTALS":
            break
    out.setdefault(str(year), {})[kind] = tab
json.dump(out, open(os.path.join(root, "work", "fhwa_totals.json"), "w"), indent=0)
for y in sorted(out):
    d = out[y]
    print(y, {k: v.get("TOTALS", {}).get("bridges") for k, v in d.items()}, len(d.get("cond", d.get("def"))))
