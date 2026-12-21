# Power BI reporting layer

This folder holds the Power BI side of the project: the semantic model,
the DAX measures, the queries that load the exported CSVs, and previews
of the report pages. The model is committed as a Power BI Project
(PBIP) with the model defined in TMDL, so tables, relationships, DAX
measures, and Power Query steps are all text that reviews in git like
the rest of the project.

Languages and tools: SQL, Python, dbt, DuckDB, Power BI, DAX,
Power Query (M), TMDL, YAML, GitHub Actions.

## The published report

The published report has three pages — Executive Overview,
Utilization & Payer Analysis, and Encounter Details — shown in the
previews below.

[View Interactive Power BI Report](https://app.powerbi.com/view?r=eyJrIjoiMjVlMDljZjItM2E5ZS00YjliLWI1MDUtNTg1NDZmMGMyNmI4IiwidCI6IjU2NTQ0MmFkLTQ4NDEtNDZjOS05NGI2LTkyNDNlYzhiMzQ2ZSIsImMiOjF9)

No sign-in required.

What is included in this folder is `HealthcareAnalytics.pbip`: a
semantic model with 9 tables, 12 relationships, and 21 DAX measures
that the three-page report builds on.

Opening, refreshing, and click-testing the included project in Power BI
Desktop is still pending. The steps below are the intended path, and
the checks at the end of this file are the ones still to run in Desktop
before this is called verified.

```text
powerbi/
  HealthcareAnalytics.pbip                  open this in Power BI Desktop
  HealthcareAnalytics.SemanticModel/        TMDL semantic model (9 tables)
    definition/tables/*.tmdl                tables and DAX measures
    definition/relationships.tmdl           12 relationships
    definition/expressions.tmdl             DataFolder parameter
  HealthcareAnalytics.Report/               three-page report (PBIR)
  preview/*.png                             page previews (below)
  queries/*.pq                              Power Query (M) per table
  dax/measures.dax                          all 21 DAX measures, reviewed source
  report/pages-spec.md                      page-by-page visual spec
  report/pages.json                         same spec, machine-readable
  theme/healthcare-theme.json               report theme
  data/                                     exported CSVs (gitignored)
```

## The model

The model is a star schema. `fct_encounters` (one row per visit) and
`fct_claims` (one row per claim) are separate facts because they are at
different grains; combining them would double-count cost. Both join to
`dim_patient`, `dim_provider`, `dim_payer`, and a calculated `dim_date`
(2016–2026, marked for time intelligence). `fct_conditions` holds the
3,482 condition records, linked to encounters by encounter ID and to
`dim_condition` by condition code (kept as text). `mart_daily_encounters`
is a pre-aggregated daily rollup for trend tiles.

![Power BI Desktop Model view](preview/model-view.png)

## The three pages

1. **Executive Overview** — visits, costs, payer coverage, and the
   patient's share.

   ![Executive Overview](preview/executive-overview.png)

2. **Utilization & Payer Analysis** — compares visit types and payers
   and includes the encounter register.

   ![Utilization & Payer Analysis](preview/utilization-payer-analysis.png)

3. **Encounter Details** — search by encounter ID and review the visit,
   its charges, and its linked conditions.

   ![Encounter Details](preview/encounter-details.png)

## How the filters behave

- **Claims follow service date and primary payer.** A claim counts in
  the year of its service date and under its primary payer, which can
  differ from the encounter's date and payer.
- **Filtering by encounter class does not change the claims count.**
  Claims have no encounter class and there is no relationship from
  `fct_encounters` to `fct_claims`, so the class filter narrows
  encounter numbers only. This is by design.
- **2026 is partial through June 29, 2026.** Do not compare 2026 totals
  or year-over-year figures against full years without saying so.
- The encounter ID search and visit date on Encounter Details are local
  to that page; year, encounter class, and payer selections are the
  ones meant to carry across the first two pages.

## Measures

The included model has 21 DAX measures. Sixteen live on
`fct_encounters` (volume, cost and coverage, claims, time intelligence)
and five on `fct_conditions` (condition records, patients and encounters
with conditions, first/last recorded). All 21 are listed in
[dax/measures.dax](dax/measures.dax); keep that file and the TMDL in
sync when editing.

Five of the measures repeat the MetricFlow definitions in
`../models/marts/_semantic.yml` — Total Encounter Cost, Total
Encounters, Average Cost per Encounter, Total Payer Coverage, and Payer
Coverage Rate — with the same formulas, so Power BI and dbt report the
same numbers for the same filters. MetricFlow is the definition layer
for querying the warehouse; DAX is what Power BI calculates with, and it
carries the extra report-only calculations (claims, outstanding
amounts, YTD/YoY, conditions) that MetricFlow does not define.

## Open and refresh

1. Export the marts to CSV from the repo root:

   ```bash
   dbt build
   python3 scripts/export_for_powerbi.py
   ```

   This writes the eight CSVs the model loads to `powerbi/data/`:
   `dim_patient`, `dim_provider`, `dim_payer`, `dim_condition`,
   `fct_encounters`, `fct_claims`, `fct_conditions`, and
   `mart_daily_encounters`. `dim_date` is calculated in DAX and needs
   no file.

2. In Power BI Desktop, enable the preview features before opening the
   project: File > Options and settings > Options > Preview features >
   "Power BI Project (.pbip) save option", "Store semantic model using
   TMDL format", and "Store reports using enhanced metadata format
   (PBIR)". Restart Desktop after enabling them.

3. Open `powerbi/HealthcareAnalytics.pbip` (File > Open, or
   double-click). Extract or clone the full repo first — do not open
   the project from inside a zip file, or Desktop will not find the
   sibling folders.

4. Point the model at your export folder: Home > Transform data >
   Manage Parameters > `DataFolder` > set it to the full path of
   `powerbi/data` on your machine, for example
   `C:\healthcare-analytics\powerbi\data`.

5. Home > Refresh. All eight CSV tables load; `dim_date` calculates in
   the model.

The published three-page report can be explored live without a
refresh, using the link at the top of this file.

To refresh later, re-run the export script (after `dbt build` if the
data changed) and press Refresh in Power BI Desktop.

## Refresh from DuckDB or Snowflake instead

Instead of CSV files, Power BI can query the DuckDB database that dbt
builds: run `dbt build` so `dev.duckdb` exists, install the DuckDB ODBC
driver, create a DSN pointing at the file, then use Get data > ODBC and
select the mart tables. Note the DuckDB file is single-writer: do not
refresh while `dbt build` is writing.

Snowflake is a migration option for the dbt project (see
`../docs/snowflake-notes.md`), not something tested here. If the
project is run against Snowflake, the native connector can load the
same mart tables — table and column names are identical, so the
relationships and DAX measures work unchanged.

## Still to verify in Power BI Desktop

These have not been done yet and should not be assumed:

- Open `HealthcareAnalytics.pbip` with the preview features enabled and
  confirm it loads without errors.
- Refresh from the eight exported CSVs and confirm the totals: 5,769
  encounters, 13,167 claims, $12,447,819.15 encounter cost,
  $9,229,561.51 payer coverage (74.15%), 3,482 condition records.
- Click through the filters on each page: year, encounter class, and
  payer narrow the encounter numbers; the claims count does not move
  with encounter class; reset returns every page to the unfiltered
  totals.
- On Encounter Details, open one encounter with linked conditions and
  one without, and confirm the charges and condition list match the
  exported data.

## Notes

- Data is synthetic (Synthea via Kaggle, see `../docs/data-source.md`):
  no real PHI, direct identifiers already dropped upstream.
- `powerbi/data/*.csv` is gitignored. The export script regenerates it
  from the built DuckDB marts.
- The interactive web version of the report is linked from the main
  README.
