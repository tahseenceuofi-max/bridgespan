"""Assemble the upload folder: README, CITATION.cff, datapackage.json, LICENSE, zips and checksums.

Usage: python finalize.py ROOT --doi 10.5281/zenodo.NNNNNNN [--version 1.0.0] [--date YYYY-MM-DD]
Expects work/final/data (panel, bridges, transitions), work/final/figures, out/ (validation tables),
work/final/upload/ (CSV exports from export_csv.py).
"""
import argparse
import glob
import hashlib
import json
import os
import shutil
import zipfile

ap = argparse.ArgumentParser()
ap.add_argument("root")
ap.add_argument("--doi", default="10.5281/zenodo.PENDING")
ap.add_argument("--version", default="1.0.0")
ap.add_argument("--date", default="2026-12-05")
a = ap.parse_args()
ROOT = a.root
CODE = os.path.join(ROOT, "code")
FINAL = os.path.join(ROOT, "work", "final")
D, FIG, U = os.path.join(FINAL, "data"), os.path.join(FINAL, "figures"), os.path.join(FINAL, "upload")
OUT = os.path.join(ROOT, "out")
os.makedirs(U, exist_ok=True)
YEAR = a.date[:4]
TITLE = "BridgeSpan: a harmonized U.S. National Bridge Inventory panel, 1992–2026"
AUTHORS = [
    {"family": "Talukder", "given": "Mohd Tahseen Islam", "orcid": "0009-0008-1834-8343", "email": "talu7809@vandals.uidaho.edu"},
    {"family": "Sajib", "given": "Mahabub Hasan", "orcid": "0009-0007-3181-0638", "email": "saji1958@vandals.uidaho.edu"},
]
AFF = "Department of Civil and Environmental Engineering, University of Idaho, Moscow, ID, USA"
ST = json.load(open(os.path.join(ROOT, "out", "stats.json")))
ABSTRACT = (f"BridgeSpan is a harmonized bridge-year panel of the U.S. National Bridge Inventory from 1992 to 2026 "
            f"({ST['records_total']:,} records, {ST['bridges_total']:,} bridges). It bridges FHWA's 1995 Coding Guide "
            f"format (1992-2025) and the new SNBI format (2026) with one set of variables, units and codes, follows "
            f"bridges across renumberings, provides {ST['transitions_total']:,} year-to-year rating pairs with a fixed "
            f"train/validation/test split, and is checked against FHWA's published bridge counts and Good/Fair/Poor totals.")


def zip_dir(src, dst, arc_root):
    with zipfile.ZipFile(dst, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        for f in sorted(glob.glob(os.path.join(src, "**", "*"), recursive=True)):
            if os.path.isfile(f) and "__pycache__" not in f:
                z.write(f, os.path.join(arc_root, os.path.relpath(f, src)))


def zip_files(files, dst, arc_root):
    with zipfile.ZipFile(dst, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        for f in files:
            z.write(f, os.path.join(arc_root, os.path.basename(f)))


# data files
PARTS = [(1992, 2003), (2004, 2015), (2016, 2026)]  # three parts per format keep every file well under 500 MB


def zip_years(pattern, dst, arc_root, y0, y1):
    with zipfile.ZipFile(dst, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        for y in range(y0, y1 + 1):
            for f in sorted(glob.glob(pattern.format(y=y))):
                z.write(f, os.path.join(arc_root, os.path.basename(f)))


for y0, y1 in PARTS:
    dst = os.path.join(U, f"bridgespan_panel_{y0}_{y1}_parquet.zip")
    if not os.path.exists(dst):
        zip_years(os.path.join(D, "panel", "bridgespan_panel_{y}.parquet"), dst, "bridgespan_panel_parquet", y0, y1)
for f in ("bridgespan_bridges.parquet", "bridgespan_transitions.parquet"):
    if not os.path.exists(os.path.join(U, f)):
        shutil.copy2(os.path.join(D, f), os.path.join(U, f))
shutil.copy2(os.path.join(CODE, "codebook.csv"), os.path.join(U, "codebook.csv"))
# validation
val = [os.path.join(OUT, f) for f in ("validation_national.csv", "validation_by_state.csv", "format_agreement_2025.csv",
                                      "load_rating_check_2025.csv", "load_rating_check_2025_by_state.csv",
                                      "rating_change_by_year.csv", "link_test.csv", "baseline_results.csv", "stats.json")]
val += [os.path.join(ROOT, "work", "release", f) for f in ("link_summary.csv", "link_log_2026.csv")]
logs = {}
for f in sorted(glob.glob(os.path.join(ROOT, "work", "panel_years", "*.log.json"))):
    logs[os.path.basename(f).replace(".log.json", "")] = json.load(open(f))
json.dump(logs, open(os.path.join(OUT, "build_logs.json"), "w"), indent=1)
val.append(os.path.join(OUT, "build_logs.json"))
zip_files(val, os.path.join(U, "validation.zip"), "validation")
zip_files(sorted(glob.glob(os.path.join(FIG, "*"))), os.path.join(U, "figures.zip"), "figures")
code_files = [f for f in sorted(glob.glob(os.path.join(CODE, "*"))) if os.path.isfile(f)
              and not f.endswith(("_v1.py", "pilot.py", "filter_profile.py", "filter_states.py", "patch_insp.py",
                                  "README.template.md"))]
zip_files(code_files, os.path.join(U, "code.zip"), "code")

# README
readme = open(os.path.join(CODE, "README.template.md"), encoding="utf-8").read()


def rng(vals, nd=2):
    lo, hi = min(vals), max(vals)
    return f"{lo:.{nd}f}" if round(lo, nd) == round(hi, nd) else f"{lo:.{nd}f}–{hi:.{nd}f}"


ch, lt, ag, bl = ST["change"], ST["link_test"], ST["agreement"], ST["baseline"]
comp = ["deck", "superstructure", "substructure"]
nf = ST["not_found_pct_by_year"]


def auc(model, where):
    return rng([r["auroc"] for r in bl if r["model"] == model and r["evaluated_on"] == where])


miss = ST["missing_pct_2025_vs_2026"]
vals = {
    "{{VERSION}}": a.version, "{{DATE}}": a.date, "{{DOI}}": a.doi, "{{YEAR}}": YEAR,
    "{{RECORDS}}": f"{ST['records_total']:,}", "{{NCOL}}": str(ST["n_columns"]), "{{BRIDGES}}": f"{ST['bridges_total']:,}",
    "{{BRIDGES35}}": f"{ST['bridges_all_35_years']:,}", "{{PAIRS}}": f"{ST['transitions_total']:,}",
    "{{IDAHO_ROWS}}": f"{ST['idaho_rows']:,}", "{{COUNT_MAXPCT}}": f"{ST['count_max_abs_diff_pct_1992_2009']:.2f}",
    "{{GFP_EXACT}}": str(ST["gfp_exact_years"]), "{{GFP_YEARS}}": str(ST["gfp_years"]), "{{GFP_MAXDIFF}}": str(ST["gfp_max_abs_diff_sum"]),
    "{{LOC_PCT}}": f"{ST['bridges_with_location_pct']:.1f}", "{{LOC2026}}": f"{ST['location_2026_pct']:.2f}",
    "{{LOC_TOTAL}}": f"{ST['link_totals']['location'] + ST['link_totals']['location_lookback']:,}",
    "{{DUP_MAX}}": f"{ST['dup_id_max_pct'][0]:.2f}",
    "{{REC_MIN}}": f"{min(r['recall_with_coordinates_pct'] for r in lt):.0f}", "{{REC_MAX}}": f"{max(r['recall_with_coordinates_pct'] for r in lt):.0f}",
    "{{PREC_MIN}}": f"{min(r['precision_pct'] for r in lt):.2f}", "{{PREC_MAX}}": f"{max(r['precision_pct'] for r in lt):.2f}",
    "{{N_MATCHED}}": f"{ST['agreement_matched']:,}", "{{AGREE_N}}": str(len(ag)),
    "{{AGREE_OK}}": str(sum(1 for v in ag.values() if v >= 99.8)),
    "{{FMT_COMP_2025}}": rng([ch["2025"][f"{c}_changed_pct_same_insp"] for c in comp], 1),
    "{{FMT_COMP_2026}}": rng([ch["2026"][f"{c}_changed_pct_same_insp"] for c in comp], 1),
    "{{FMT_CH_2025}}": f"{ch['2025']['channel_changed_pct_same_insp']:.1f}", "{{FMT_CH_2026}}": f"{ch['2026']['channel_changed_pct_same_insp']:.1f}",
    "{{CH_ALL_2025}}": f"{ch['2025']['channel_changed_pct']:.1f}", "{{CH_ALL_2026}}": f"{ch['2026']['channel_changed_pct']:.1f}",
    "{{DECK_ALL_2025}}": f"{ch['2025']['deck_changed_pct']:.1f}", "{{DECK_ALL_2026}}": f"{ch['2026']['deck_changed_pct']:.1f}",
    "{{SUP_ALL_2025}}": f"{ch['2025']['superstructure_changed_pct']:.1f}", "{{SUP_ALL_2026}}": f"{ch['2026']['superstructure_changed_pct']:.1f}",
    "{{TEMP_SHARE}}": f"{ST['temp_code_share_2026_pct']:.0f}",
    "{{LR_TON_N}}": f"{ST['load_rating']['tonnage_methods']['bridges']:,}", "{{LR_RF_N}}": f"{ST['load_rating']['rf_methods']['bridges']:,}",
    "{{AUC_M}}": auc("markov_rating_only", "test_1993_2025"), "{{AUC_M26}}": auc("markov_rating_only", "test_2026_format_change"),
    "{{AUC_G}}": auc("gradient_boosted_trees", "test_1993_2025"), "{{AUC_G26}}": auc("gradient_boosted_trees", "test_2026_format_change"),
    "{{NOINSP}}": f"{ST['noinsp_2026_pct']:.0f}", "{{NORATING}}": str(ST["no_rating_2026"]),
    "{{MISS_SCOUR_25}}": f"{miss['scour_critical'][0]:.0f}", "{{MISS_SCOUR_26}}": f"{miss['scour_critical'][1]:.0f}",
    "{{MISS_POST_26}}": f"{miss['posting_class'][1]:.1f}", "{{MISS_MAT_26}}": f"{miss['material_class'][1]:.1f}",
    "{{MISS_URBAN_26}}": f"{miss['urban'][1]:.0f}",
    "{{NF_RECENT}}": rng([v for y, v in nf.items() if int(y) >= 2015], 1), "{{NF_MAX}}": f"{max(nf.values()):.1f}",
}
for k, v in vals.items():
    readme = readme.replace(k, v)
assert "{{" not in readme, "unfilled placeholder in README"
open(os.path.join(U, "README.md"), "w", encoding="utf-8").write(readme)

# CITATION.cff
cff = ["cff-version: 1.2.0", "message: \"If you use this dataset, please cite it as below.\"", "type: dataset",
       f"title: \"{TITLE}\"", f"version: \"{a.version}\"", f"doi: \"{a.doi}\"", f"date-released: \"{a.date}\"",
       "license: CC-BY-4.0", "authors:"]
for au in AUTHORS:
    cff += [f"  - family-names: \"{au['family']}\"", f"    given-names: \"{au['given']}\"",
            f"    orcid: \"https://orcid.org/{au['orcid']}\"", f"    email: \"{au['email']}\"",
            f"    affiliation: \"{AFF}\""]
cff += ["contact:", "  - family-names: \"Sajib\"", "    given-names: \"Mahabub Hasan\"",
        "    email: \"saji1958@vandals.uidaho.edu\"", f"abstract: \"{ABSTRACT}\"",
        "keywords:", "  - National Bridge Inventory", "  - SNBI", "  - bridge condition", "  - deterioration modeling",
        "  - infrastructure", "  - panel data", "  - FHWA"]
open(os.path.join(U, "CITATION.cff"), "w", encoding="utf-8").write("\n".join(cff) + "\n")

# LICENSE
open(os.path.join(U, "LICENSE"), "w", encoding="utf-8").write(
    f"BridgeSpan (c) {YEAR} Mohd Tahseen Islam Talukder and Mahabub Hasan Sajib.\n\n"
    "This dataset is licensed under the Creative Commons Attribution 4.0 International License (CC BY 4.0).\n"
    "You may share and adapt it for any purpose, including commercially, as long as you give appropriate credit,\n"
    "provide a link to the license, and indicate if changes were made.\n"
    "Full legal code: https://creativecommons.org/licenses/by/4.0/legalcode\n\n"
    "The source National Bridge Inventory files are works of the U.S. Government (Federal Highway Administration)\n"
    "and are not subject to copyright in the United States. The code in code.zip is released under the same license.\n")

# datapackage.json
import csv
fields = [{"name": r["variable"], "type": {"integer": "integer", "float": "number", "boolean": "boolean"}.get(r["type"], "string"),
           "description": r["unit_or_codes"] + (" - " + r["notes"] if r["notes"] else "")}
          for r in csv.DictReader(open(os.path.join(CODE, "codebook.csv"), encoding="utf-8"))]
dp = {"name": "bridgespan", "title": TITLE, "version": a.version, "id": f"https://doi.org/{a.doi}",
      "licenses": [{"name": "CC-BY-4.0", "path": "https://creativecommons.org/licenses/by/4.0/"}],
      "contributors": [{"title": f"{x['given']} {x['family']}", "path": f"https://orcid.org/{x['orcid']}",
                        "role": "author"} for x in AUTHORS],
      "sources": [{"title": "FHWA National Bridge Inventory", "path": "https://www.fhwa.dot.gov/bridge/nbi.cfm"}],
      "description": ABSTRACT,
      "resources": [
          {"name": "panel", "path": [f"bridgespan_panel_{a}_{b}_parquet.zip" for a, b in PARTS],
           "format": "parquet", "description": "One Parquet file per year, 1992-2026, in three zip parts",
           "schema": {"fields": fields, "primaryKey": ["year", "bridge_uid"]}},
          {"name": "panel_csv", "path": [f"bridgespan_panel_{a}_{b}_csv.zip" for a, b in PARTS],
           "format": "csv", "description": "One CSV file per year, 1992-2026, in three zip parts"},
          {"name": "bridges", "path": "bridgespan_bridges.parquet", "format": "parquet"},
          {"name": "transitions", "path": "bridgespan_transitions.parquet", "format": "parquet"},
          {"name": "codebook", "path": "codebook.csv", "format": "csv"}]}
json.dump(dp, open(os.path.join(U, "datapackage.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)

# checksums
lines = []
for f in sorted(os.listdir(U)):
    if f == "SHA256SUMS.txt":
        continue
    h = hashlib.sha256()
    with open(os.path.join(U, f), "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    lines.append(f"{h.hexdigest()}  {f}")
open(os.path.join(U, "SHA256SUMS.txt"), "w").write("\n".join(lines) + "\n")
for f in sorted(os.listdir(U)):
    print(f"{os.path.getsize(os.path.join(U, f)) / 1e6:10.1f} MB  {f}")
