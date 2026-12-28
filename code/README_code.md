# Rebuilding BridgeSpan

Python 3.11+ with pandas, pyarrow and matplotlib. Run each step from any folder with ROOT = an empty working folder
that contains this `code/` folder. Downloads come from www.fhwa.dot.gov. On two CPUs the whole build takes about 1.5 hours.

| Step | Command | Output |
|---|---|---|
| 1 | `python resolve_cg.py ROOT/work/cg_urls.json` | `work/cg_urls.json` and `work/cg_url_list.txt`: the real file name of each year's national zip |
| 2 | `bash download_cg.sh ROOT` | `raw/cg_txt/YYYY.txt`, 1992-2025 |
| 3 | `bash get_snbi.sh ROOT` | `raw/snbi_all/2025/*.json`, `raw/snbi_all/2026/*.json` (needs `work/snbi_json_links_YYYY.txt`, the JSON links from FHWA's nbi_data pages, extracted from FHWA's `bridge/nbi/nbi_data_2025.cfm` and `nbi_data_2026.cfm` pages with `links.py`) |
| 4 | `python parse_codemap.py PAGE.html ROOT/work/codemap.json` | owner and other code maps from FHWA's SNBI Detailed Code Mapping page (`bridge/snbi/codemapping.cfm`, saved as HTML) |
| 5 | `python make_state_boxes.py ROOT` | `code/state_boxes.json` (state bounding boxes from the 2025 file) |
| 6 | `python build_year.py ROOT 1992 ... 2026` and `python build_year.py ROOT 2025 --snbi` | `work/panel_years/YYYY.parquet`, `2025_snbi.parquet`, one log per year |
| 7 | `python parse_fhwa_tables.py ROOT` then `python validate_totals.py ROOT` | FHWA's published totals and the comparison (`out/validation_*.csv`) |
| 8 | `python assemble.py ROOT` | linked panel and `link_summary.csv` |
| 9 | `python package_panel.py ROOT` | final yearly Parquet files with fixed types |
| 10 | `python derive.py ROOT` | `bridgespan_transitions.parquet`, `bridgespan_bridges.parquet` |
| 11 | `python agreement.py ROOT`, `python summaries.py ROOT`, `python figures.py ROOT` | format agreement, load-rating check, change rates, figures |
| 12 | `python export_csv.py ROOT` then `python finalize.py ROOT --doi ...` | the upload folder |

`nbi_parse.py` holds the shared readers and code maps; `cg_layout_2025.json` is FHWA's fixed-width record layout;
`codebook.csv` documents every output variable. FHWA's tables for step 7 are the pages `bridge/nbi/no10/defbrYY.cfm`
(1992-2017) and `bridge/nbi/no10/conditionYY.cfm` (2009-2026), saved to `web/fhwa_tables/`.

## Baseline and analyses

These steps read the final files only. After a rebuild the files are in place. To run the steps on the downloaded
deposit instead, unzip the three `bridgespan_panel_*_parquet.zip` files, move the yearly files from
`bridgespan_panel_parquet/` to `ROOT/work/final/data/panel/`, and put `bridgespan_transitions.parquet` in
`ROOT/work/final/data/`. `baseline.py` also needs scikit-learn.

| Command | Output |
|---|---|
| `python baseline.py ROOT` | `out/baseline_results.csv`: the rating-only and the gradient-boosted reference models, fitted on a 30% sample of the training pairs and scored on all test pairs |
| `python inspection_intervals.py ROOT` | `out/paper/inspection_intervals_*.csv` and `designated_interval_2025.csv`: months between successive routine inspection dates |
| `python persistent_poor.py ROOT` | `out/paper/persistent_poor_summary.csv` and `years_in_poor_condition_YYYY.csv`: consecutive years in Poor condition |
| `python case_histories.py ROOT` | `out/paper/case_histories.csv`: the reported histories of the I-35W bridge and the Fern Hollow Bridge |
| `python figures_paper2.py ROOT` | two figures drawn from these tables, in `work/final/figures/` |

In the deposit these tables are in `validation.zip`.
