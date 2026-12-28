# BridgeSpan: a harmonized U.S. National Bridge Inventory panel, 1992–2026

[![DOI](https://img.shields.io/badge/DOI-10.5281%2Fzenodo.24915907-blue)](https://doi.org/10.5281/zenodo.24915907) [![License: CC BY 4.0](https://img.shields.io/badge/License-CC%20BY%204.0-lightgrey.svg)](https://creativecommons.org/licenses/by/4.0/)

**Version 1.1.0 · Released 2026-12-06 · License CC BY 4.0**

This repository holds the code, documentation, figures, validation tables and a small sample. The full data (2.0 GB) are on Zenodo: [https://doi.org/10.5281/zenodo.24915907](https://doi.org/10.5281/zenodo.24915907). A copy of the Parquet files is on [Kaggle](https://www.kaggle.com/datasets/fabtalukder/bridgespan-us-bridge-inventory-panel-1992-2026). 

## Use it online: BridgeSpan Explorer

**[Open the BridgeSpan Explorer](https://tahseenceuofi-max.github.io/bridgespan/)** in any browser. It is free, open source and needs no account or installation.

It shows, for every state: bridge condition since 1992, ratings that changed without a new inspection, how complete the first SNBI year is, and how long ratings last before they drop. The page is the single file [`index.html`](index.html), so you can also download it and use it offline. Its tables and the scripts behind them are archived at [https://doi.org/10.5281/zenodo.24876235](https://doi.org/10.5281/zenodo.24876235).

## Terms of use: cite all three

BridgeSpan and the Explorer are free to use under CC BY 4.0, which requires credit. If you use the data, or a number, table or figure from the Explorer, cite:

1. **Dataset:** Talukder, M. T. I., & Sajib, M. H. (2026). *BridgeSpan: a harmonized U.S. National Bridge Inventory panel, 1992–2026* (Version 1.1.0) [Data set]. Zenodo. https://doi.org/10.5281/zenodo.24915907
2. **Explorer:** Talukder, M. T. I., & Sajib, M. H. (2026). *BridgeSpan Explorer: an interactive view of U.S. highway bridge condition, 1992–2026* (Version 1.0.0) [Interactive dashboard]. Zenodo. https://doi.org/10.5281/zenodo.24876235
3. **Paper:** Talukder, M. T. I., & Sajib, M. H. (2026). *BridgeSpan: A harmonized 35-year inspection data set of U.S. highway bridges and benchmark data for deterioration models*. Manuscript in preparation. The published reference will be added here.


The DOI of this version is [10.5281/zenodo.24915907](https://doi.org/10.5281/zenodo.24915907). Version 1.0.0 is [10.5281/zenodo.24875567](https://doi.org/10.5281/zenodo.24875567). The data files are the same in both versions (see Versions).

Authors (equal contribution):
- Mohd Tahseen Islam Talukder, University of Idaho, [ORCID 0009-0008-1834-8343](https://orcid.org/0009-0008-1834-8343)
- Mahabub Hasan Sajib (corresponding author, saji1958@vandals.uidaho.edu), University of Idaho, [ORCID 0009-0007-3181-0638](https://orcid.org/0009-0007-3181-0638)

Both authors are in the Department of Civil and Environmental Engineering, University of Idaho, Moscow, ID, USA.

## Why this dataset

The Federal Highway Administration (FHWA) has published the National Bridge Inventory (NBI) every year since 1992. Until 2025 it used the 1995 *Recording and Coding Guide* format. From 2026 it uses the new *Specifications for the National Bridge Inventory* (SNBI), which renames, splits and recodes most items. The yearly files also change layout over time: comma-delimited files up to 2011, then fixed-width text, then JSON from 2025.

As a result, anyone who wants to follow bridges over time has to rebuild the same pipeline. BridgeSpan does that work once, openly, and checks it against FHWA's own published totals:

- **One table, 35 years.** 21,063,153 bridge-year records, 1992–2026, with the same 58 variables, units and codes in every year.
- **Bridges you can follow.** 848,215 bridges, each with a stable `bridge_uid`. Bridges are followed across renumberings and across the 2025→2026 format change. 383,889 bridges appear in all 35 years.
- **Ready for deterioration models.** 20,191,453 year-to-year pairs with 24 bridge attributes, a fixed train/validation/test split by bridge, and a baseline model to beat.
- **Checked against FHWA.**
  - Bridge counts match FHWA's published totals exactly for 2010–2025, and within 0.11% for 1992–2009.
  - Good/Fair/Poor counts match exactly in 13 of the 18 years FHWA publishes them, and within 50 bridges in the others.
- **The 2025→2026 format change, measured.** See "What we found".

## Get the data

The data files are too large for a Git repository. Download them from Zenodo: [https://doi.org/10.5281/zenodo.24915907](https://doi.org/10.5281/zenodo.24915907). Checksums are in `docs/SHA256SUMS.txt`.

| Here | Contents |
|---|---|
| `index.html` | The BridgeSpan Explorer |
| `code/` | Every script that builds the dataset from FHWA's files, the baseline and the further analyses (start with `code/README_code.md`) |
| `docs/` | Codebook, machine-readable description, checksums of the Zenodo files |
| `figures/` | Five figures (PNG and PDF) |
| `validation/` | Comparisons with FHWA totals, linking tests, baseline results and analysis tables |
| `sample/` | Idaho records of 2025 and 2026, the last year in the old format and the first in the new one |

## Files on Zenodo

| File | What it is | Rows |
|---|---|---|
| `bridgespan_panel_1992_2003_parquet.zip`, `..._2004_2015_parquet.zip`, `..._2016_2026_parquet.zip` | The panel: one Parquet file per year, `bridgespan_panel_YYYY.parquet`. Unzip all three parts into the same folder | 21,063,153 |
| `bridgespan_panel_1992_2003_csv.zip`, `..._2004_2015_csv.zip`, `..._2016_2026_csv.zip` | The same panel as one CSV per year | 21,063,153 |
| `bridgespan_bridges.parquet` / `.csv.gz` | One row per bridge: first and last year, latest attributes, best location, split | 848,215 |
| `bridgespan_transitions.parquet` | One row per bridge and consecutive pair of years (t, t+1): ratings at both, attributes at t, flags | 20,191,453 |
| `bridgespan_sample_idaho.csv` | The Idaho part of the panel, for a quick look in Excel | 148,265 |
| `codebook.csv` | Every variable: type, units or codes, source item in each format, notes | 58 |
| `validation.zip` | Comparisons with FHWA totals, format agreement, linking tests, baseline results, tables of the inspection intervals, of the years in Poor condition and of two bridge histories, build logs | |
| `figures.zip` | Five figures (PNG and PDF) | |
| `code.zip` | Every script used to build the dataset from FHWA's files, the baseline and the further analyses | |
| `CITATION.cff`, `datapackage.json`, `LICENSE`, `SHA256SUMS.txt` | Citation, machine-readable description, license, checksums | |

## Quick start

Python (pandas with pyarrow):

```python
import pandas as pd
panel = pd.read_parquet("bridgespan_panel_parquet/")          # all years need about 15 GB of memory; filter or read one year on a laptop
y2026 = pd.read_parquet("bridgespan_panel_parquet/bridgespan_panel_2026.parquet")
idaho = pd.read_parquet("bridgespan_panel_parquet/", filters=[("state_fips", "=", 16)])
one = idaho[idaho.bridge_uid == "16:000000000016820"].sort_values("year")   # one bridge over time
tr = pd.read_parquet("bridgespan_transitions.parquet", filters=[("split", "=", "train")])
```

R (arrow):

```r
library(arrow); library(dplyr)
panel <- open_dataset("bridgespan_panel_parquet/")
panel |> filter(state_fips == 16) |> count(year, condition_class) |> collect()
```

Excel: open `bridgespan_sample_idaho.csv`, or any yearly CSV from the CSV zips (each year has fewer than 1,048,576 rows).

## What is in the panel

| Group | Variables |
|---|---|
| Identity and linking | `year`, `bridge_uid`, `state_fips`, `bridge_id`, `link_method`, `previous_id`, `source_format`, `format_transition`, `dup_id_in_year` |
| Location and ownership | `county`, `lat`, `lon`, `coord_encoding`, `owner`, `nhs`, `functional_class`, `urban` |
| Age and traffic | `year_built`, `year_reconstructed`, `adt`, `adt_year`, `aadt_truck`, `lanes_on`, `detour_mi` |
| Structure | `material_class`, `design_type`, `design_class`, `spans_main`, `max_span_ft`, `length_ft`, `deck_width_ft`, `deck_area_sqft`, `skew_deg` |
| Deck | `deck_type`, `wearing_surface`, `deck_protection`, `rebar_protection` |
| Condition | `deck`, `superstructure`, `substructure`, `channel`, `culvert`, `lowest_rating`, `condition_class`, `condition_class_reported` |
| Inspection, posting, scour, load | `routine_insp_ym`, `insp_interval_months`, `posting_class`, `scour_critical`, `inv_rf`, `opr_rf`, `rating_method` |
| Raw SNBI codes (2026) | `material_code_snbi`, `scour_code_snbi`, `scour_vuln_snbi`, `posting_code_snbi`, `work_code_snbi`, `temp_codes` |

`codebook.csv` gives the type, units or codes, and the source item in each format for every variable.

## How the data were built

1. **Download.** FHWA's national files for 1992–2025 (Coding Guide format) and the per-state SNBI JSON files for 2025 and 2026 were downloaded from fhwa.dot.gov on 1–5 December 2026.
2. **Read each layout.**
   - 1992–2011 comma-delimited files: three text fields hold unescaped apostrophes, which break standard CSV readers on 2–13 rows per year. These rows were repaired from the known field widths, and no row was lost.
   - 2012–2025 fixed-width files: read with FHWA's published 2025 record layout.
   - 2026 SNBI JSON: read item by item, using the H01 highway feature, the main span set, the latest routine inspection, the latest posting status and the reported work events.
3. **Keep highway bridges.** The files up to 2009 also hold route-under records and non-bridge structures. Like FHWA's tables, BridgeSpan keeps record type 1 with Item 112 = Y and highway service (Item 42A = 1, 4, 5, 6, 7 or 8). FHWA's files from 2010 hold only highway bridges and are kept whole.
4. **Harmonize.** Units are feet, square feet and miles, as in SNBI.
   - Deck area is Item 49 × Item 52, or Item 49 × Item 32 when Item 52 is 0. This is FHWA's own rule.
   - Coding Guide load ratings (Items 64/66, metric tons) are converted to rating factors with FHWA's crosswalk rule: divide by 32.4 for rating-factor methods (6, 7, 8, D, E, F) and by 32.67 otherwise.
   - Owner, functional class, design type, deck type, wearing surface and deck protection are translated with FHWA's Detailed Code Mapping, then grouped into classes that exist in both formats. Materials, posting status and scour criticality are grouped the same way. The raw SNBI codes are kept alongside.
5. **Condition class.** Good/Fair/Poor are computed the same way in every year from the lowest of the deck, superstructure, substructure and culvert ratings (23 CFR 490 Subpart D). FHWA's own field is kept as `condition_class_reported` where it exists. The two agree for 100% of bridges in 2017, 2025 and 2026.
6. **Ratings are kept as reported.** Nothing is smoothed or imputed. Impossible values are set to null and counted in the build logs:
   - year built before 1700 or after the file year
   - reconstruction before construction
   - coordinates outside the state
7. **Coordinates.** Items 16/17 are specified in degrees-minutes-seconds. Some state-years submitted decimal degrees in the same digits, or shifted digits. Each state-year gets a primary decoding, and records are checked against the state's bounding box. `coord_encoding` records what was done. The bridges table gives each bridge its latest well-decoded location: 94.3% of bridges have one, and 99.96% of 2026 records do.
8. **Follow bridges.** A registry keeps each bridge's current number, last location, year built and length. Each year's records are linked to it in this order (`link_method`):
   - `exact`: same structure number as the year before;
   - `leading_zeros`, `previous_id` (2026 only): the same number without leading zeros, or the SNBI previous number (B.ID.03);
   - `exact_gap`: same number as a bridge last seen two or more years earlier;
   - `location`: a unique match within 100 m with the same year built (±1) and length (±20%);
   - `location_lookback`: the same rule, using a bridge or a location from up to three years earlier.

   `bridge_uid` keeps the number a bridge had when first seen, and `bridge_id` always shows the current number. The location rules recovered 177,324 bridge-years, including statewide renumberings such as Illinois in 2014. `validation/link_summary.csv` gives the counts by year.
9. **Transitions and split.** Pairs (t, t+1) exclude bridge numbers duplicated within a year (`dup_id_in_year`, at most 0.27% of records in any year). The split is fixed by a hash of `bridge_uid` (70% train, 10% validation, 20% test), so no bridge appears in more than one part. Flags mark pairs with a new inspection (`new_inspection`), with work or reconstruction between the two years (`reconstructed_between`), and pairs across the format change (`format_change`, `format_only_pair`).

![Figure 1](figures/fig1_condition_class_share.png)

*Figure 1 (`figures.zip`, fig1): share of bridges in Good, Fair and Poor condition, 1992–2026, computed the same way every year.*

## Checks

- **FHWA totals.** See "Why this dataset" and `validation/validation_national.csv` (Figure 5).
- **Linking by location.** We simulated a statewide renumbering for six pairs of years: the numbers of all bridges were hidden and the location rule had to find them again. It linked 82–88% of bridges that had coordinates in both years, and 99.96–99.99% of those links were correct (`validation/link_test.csv`).
- **Code mapping.** FHWA published the 2025 data in both formats. For 36 of 40 compared variables, BridgeSpan's values from the Coding Guide file agree with FHWA's SNBI file for at least 99.8% of 624,101 matched bridges. The four exceptions are FHWA conversion errors, described below (`validation/format_agreement_2025.csv`).

![Figure 5](figures/fig5_validation_counts.png)

*Figure 5 (`figures.zip`, fig5): BridgeSpan's bridge count compared with FHWA's published count, by year.*

## What we found while building it

- **The 2026 format change moved ratings without new inspections.** A bridge that was not re-inspected between two yearly files has no recorded reason to change rating. From 2024 to 2025, 0.6–0.7% of such bridges changed a deck, superstructure or substructure rating. From 2025 to 2026 it was 1.4–1.8%, and for the channel rating, which SNBI redefined, 5.5% (against 0.6% the year before). The effect is concentrated in a few states: Wisconsin, Texas and California account for 79% of the channel changes, and in the median state only 0.4% of these bridges changed. The same check picks out earlier state-level revisions, such as California and Oklahoma in 1997. `format_only_pair` marks the 2026 pairs.
- **The first SNBI year changes the year-to-year signal.** Over all bridges, the share whose channel rating changed rose from 5.6% (2024→2025) to 12.3% (2025→2026). Deck and superstructure changes rose from 6.9% and 6.7% to 9.5% and 9.4%. 63% of 2026 records still carry at least one temporary (`-T`) code, which FHWA allows during 2026–2027.
- **FHWA's 2025 SNBI conversion has two systematic errors.** Matching FHWA's two 2025 files bridge by bridge shows the following.
  - **Load rating factors are wrong.** B.LR.05 and B.LR.06 are about 10 times too small for bridges rated by tonnage methods (471,079 bridges) and about 3 times too small for rating-factor methods (149,209 bridges). Not one bridge agrees within 5% with the factor computed from Items 65/66 under FHWA's own crosswalk rule.
  - **Spans and widths were rounded to whole metres.** Maximum span length (B.G.03) and out-to-out width (B.G.05) were rounded to whole metres before conversion to feet, in 100% of records.

  BridgeSpan therefore uses the Coding Guide file for 2025 and the states' own SNBI submissions for 2026. FHWA's 2025 conversion is used only for these checks.
- **FHWA's download page links Massachusetts to Mississippi's files** (2025 and 2026). Massachusetts' own files exist at the expected address and are included here.

![Figure 2](figures/fig2_rating_change_by_year.png)

*Figure 2 (`figures.zip`, fig2): share of bridges whose rating changed from the previous year, for all bridges (a) and for bridges with no new inspection (b). Figure 3 shows linking across years; Figure 4 shows the load-rating check.*

## Baseline for deterioration models

Task: for a pair with a new inspection and no work in between, predict whether a component rating drops at the next inspection, from what is known in year t. The models are fitted on a 30% random sample of the training pairs and scored on all pairs of the test bridges (`validation/baseline_results.csv`, `code/baseline.py`).

| Model | Area under the ROC curve, pairs ending 1993–2025 | Pairs 2025→2026 |
|---|---|---|
| Rating-only Markov baseline | 0.61–0.65 | 0.64–0.68 |
| Gradient-boosted trees, 29 features | 0.74–0.76 | 0.71–0.73 |

Ranges are over the deck, superstructure and substructure. For a time-based test, train on pairs ending 2019 or earlier and test on later pairs.

## Further analyses

Three analyses of the panel are included with their scripts and result tables.

| Analysis | Script | Tables in `validation.zip` |
|---|---|---|
| Months between successive routine inspection dates of the same bridge, 1993–2025 | `code/inspection_intervals.py` | `inspection_intervals_by_period.csv`, `..._by_condition.csv`, `..._by_year.csv`, `..._by_state_2015_2025.csv`, `designated_interval_2025.csv` |
| Consecutive years in Poor condition of the bridges that are Poor in 2025 and 2026 | `code/persistent_poor.py` | `persistent_poor_summary.csv`, `years_in_poor_condition_2025.csv`, `years_in_poor_condition_2026.csv` |
| Reported histories of the I-35W bridge (Minneapolis) and the Fern Hollow Bridge (Pittsburgh) | `code/case_histories.py` | `case_histories.csv` |

The share of routine inspections made within 24 months of the previous one rose from 72% (1993–2004) to 91% (2015–2025). Of the 41,148 bridges in Poor condition in 2026, 37% have been Poor in at least 10 consecutive yearly files.

## Limitations

- **The 2025→2026 pair mixes real change with the change of format.** Treat it separately, or leave it out when estimating deterioration rates.
- **Inspection dates are missing for 15% of 2026 records.** Several states list inspection events only for bridges inspected since SNBI reporting began, so `new_inspection` is unknown for those pairs.
- **`year_reconstructed` means more in 2026.** Native SNBI records report every kind of work, a broader notion than Item 106. `work_code_snbi` gives the work codes.
- **Some 2026 items are missing more often than in 2025**, as states complete their first SNBI submissions: scour criticality is unknown for 14% of bridges (5% in 2025), posting status for 1.8%, main-span material for 1.2% and the urban flag for 7%.
- **Load ratings in the Coding Guide years (1992–2025) are capped.** Items 64/66 hold at most 99.9 metric tons, so rating factors are capped at about 3.06–3.08.
- **Some links across years are missing.** A bridge renumbered without usable coordinates starts a new `bridge_uid`. Since 2015, 0.6–1.6% of bridges per year are not found in the next year, through removal, replacement or renumbering. Some earlier years have more, up to 3.8% (Figure 3).
- **The highway filter for 1992–2009 can differ slightly from FHWA's.** Per-state differences are in `validation/validation_by_state.csv`.
- **2026 contains 57 records with no condition ratings.** FHWA's tables leave these out.
- **Condition ratings are visual judgments.** Inspectors differ, and most bridges are inspected every 24 months, so ratings often repeat from one year to the next.

## Versions

| Version | Date | Changes |
|---|---|---|
| 1.1.0 | 2026-12-06 | The baseline models are scored on all pairs of the test bridges (version 1.0.0 scored a 50% sample; the fitted models are the same). Scripts and result tables for the inspection intervals, the years in Poor condition and two bridge histories were added. `README.md`, `CITATION.cff`, `datapackage.json`, `SHA256SUMS.txt`, `code.zip` and `validation.zip` changed. The data files are unchanged |
| 1.0.0 | 2026-12-05 | First release, [10.5281/zenodo.24875567](https://doi.org/10.5281/zenodo.24875567) |

## License and citation

The data are licensed under the [Creative Commons Attribution 4.0 International license](https://creativecommons.org/licenses/by/4.0/). The source NBI files are works of the U.S. Government. How to cite: see [Terms of use](#terms-of-use-cite-all-three).

Please also acknowledge the source: Federal Highway Administration, National Bridge Inventory, https://www.fhwa.dot.gov/bridge/nbi.cfm.

Questions and corrections: saji1958@vandals.uidaho.edu.
