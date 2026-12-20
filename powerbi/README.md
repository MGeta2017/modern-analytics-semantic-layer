# Power BI reporting layer

Power BI reporting on top of the dbt marts in this repo. The semantic
model is committed as a Power BI Project (PBIP) with the model defined
in TMDL, so it reviews in git like the rest of the project: tables,
relationships, DAX measures, and Power Query steps are all text.

Languages and tools: SQL, Python, dbt, DuckDB, Snowflake-compatible,
Power BI, DAX, Power Query (M), TMDL, YAML, GitHub Actions.

## What is here

```text
powerbi/
  HealthcareAnalytics.pbip                  open this in Power BI Desktop
  HealthcareAnalytics.SemanticModel/        TMDL semantic model
    definition/tables/*.tmdl                7 mart tables + dim_date
    definition/relationships.tmdl           star-schema relationships
    definition/expressions.tmdl             DataFolder parameter
  HealthcareAnalytics.Report/               report with visuals (4 pages)
    definition/pages/*/visuals/*/visual.json  PBIR visual definitions
  preview/*.png                             dashboard previews (below)
  queries/*.pq                              Power Query (M) per table
  dax/measures.dax                          DAX measures, reviewed source
  report/pages-spec.md                      page-by-page visual spec
  report/pages.json                         same spec, machine-readable
  theme/healthcare-theme.json               report theme
  data/                                     exported CSVs (gitignored)
```

The model is a star schema: `fct_encounters` and `fct_claims` join to
`dim_patient`, `dim_provider`, `dim_payer`, and a calculated
`dim_date` (2016-2026, marked for time intelligence). The two
pre-aggregated marts (`mart_daily_encounters`,
`mart_condition_prevalence`) load as standalone tables for fast
dashboard tiles. Headline measures (Total Encounters, Total Encounter
Cost, Payer Coverage Rate, Average Cost per Encounter, plus YTD/YoY)
match the MetricFlow definitions in `models/marts/_semantic.yml`, so
Power BI and dbt report the same numbers.

## Open and refresh (CSV path, no database needed)

1. Export the marts to CSV from the repo root:

   ```bash
   python3 scripts/export_for_powerbi.py
   ```

   This writes `powerbi/data/*.csv`. If `dev.duckdb` exists from
   `dbt build` and the `duckdb` package is installed, it copies the
   built marts directly; otherwise it rebuilds the same marts from
   the committed seeds using only the Python standard library.

2. Open `powerbi/HealthcareAnalytics.pbip` in Power BI Desktop
   (File > Open, or double-click). PBIP support must be enabled:
   File > Options and settings > Options > Preview features >
   "Power BI Project (.pbip) save option".

3. Point the model at your export folder: Home > Transform data >
   Manage Parameters > `DataFolder` > set it to the full path of
   `powerbi/data` on your machine, for example
   `C:\healthcare-analytics\powerbi\data`.

4. Home > Refresh. All seven tables load from CSV; `dim_date` is
   calculated in DAX and needs no source file.

5. The four report pages (Executive, Utilization, Cost & Coverage,
   Conditions) already carry their visuals as PBIR definitions:
   cards, slicers, line, bar, column, donut, matrix, and table.
   Apply the theme if it does not load automatically:
   View > Themes > Browse for themes > `theme/healthcare-theme.json`.

## Dashboard previews

Rendered from the same exported CSVs the semantic model loads, so
the numbers match the report. Regenerate with
`python3 scripts/build_powerbi_visuals.py` after re-exporting data;
that script also rewrites the PBIR visual definitions.

### Executive

![Executive dashboard](preview/executive.png)

### Utilization

![Utilization dashboard](preview/utilization.png)

### Cost & Coverage

![Cost and Coverage dashboard](preview/cost-coverage.png)

### Conditions

![Conditions dashboard](preview/conditions.png)

To refresh later, re-run the export script (after `dbt build` if the
data changed) and press Refresh in Power BI Desktop.

## Refresh from DuckDB directly (ODBC)

Instead of CSV files, Power BI can query the DuckDB database that dbt
builds:

1. Run `dbt build` so `dev.duckdb` exists in the repo root.
2. Install the DuckDB ODBC driver from duckdb.org and create a DSN
   pointing at `dev.duckdb`.
3. In Power BI Desktop: Get data > ODBC > pick the DSN, then select
   the seven mart tables. Or keep the PBIP model and swap each
   table's Power Query source in `queries/*.pq` for an
   `Odbc.Query("dsn=DuckDB", "select * from fct_encounters")` step.

Note the DuckDB file is single-writer: close dbt runs before
refreshing, and do not refresh while `dbt build` is writing.

## Refresh from Snowflake

When the dbt project runs against Snowflake (see
`docs/snowflake-notes.md`), use the native connector instead:

1. Get data > Snowflake, enter the account and warehouse, and sign
   in. Credentials stay in Power BI; nothing is committed here.
2. Select the mart tables from the analytics database/schema, or
   replace each query source with
   `Snowflake.Databases("account", "warehouse")` navigation to the
   same seven tables. Table and column names are identical, so the
   relationships and DAX measures work unchanged.
3. Import mode suits this data size; DirectQuery also works because
   every measure is a plain aggregation over the fact tables.

## Notes

- Data is synthetic (Synthea via Kaggle, see `docs/data-source.md`):
  no real PHI, direct identifiers already dropped upstream.
- `powerbi/data/*.csv` is gitignored. The export script regenerates
  it deterministically from the seeds or the built DuckDB file.
- DAX measures live in two places on purpose: inside
  `fct_encounters.tmdl` (what Power BI loads) and in
  `dax/measures.dax` (easy to review and paste into other models).
  Keep them in sync when editing.
## Interactive web dashboard

See `../docs/dashboard.html` for a Plotly version of these visuals with year, encounter class, and payer ownership filters. Publish `docs/` with GitHub Pages to share it.
