# Power BI reporting layer

Power BI is the single reporting solution for this project. The story runs from raw healthcare data through transformation, testing, dimensional modeling, and semantic modeling to interactive Power BI reporting.

Technology stack: SQL | Python | dbt | DuckDB | MetricFlow | Power BI | DAX | GitHub Actions

## The published report

The published report has three pages: Executive Overview, Utilization & Payer Analysis, and Encounter Details.

[View Interactive Power BI Report](https://app.powerbi.com/view?r=eyJrIjoiMjVlMDljZjItM2E5ZS00YjliLWI1MDUtNTg1NDZmMGMyNmI4IiwidCI6IjU2NTQ0MmFkLTQ4NDEtNDZjOS05NGI2LTkyNDNlYzhiMzQ2ZSIsImMiOjF9)

No sign-in required. An embedded version is at `../docs/powerbi.html`.

[![Healthcare Analytics Dashboard](preview/executive-overview.png)](https://app.powerbi.com/view?r=eyJrIjoiMjVlMDljZjItM2E5ZS00YjliLWI1MDUtNTg1NDZmMGMyNmI4IiwidCI6IjU2NTQ0MmFkLTQ4NDEtNDZjOS05NGI2LTkyNDNlYzhiMzQ2ZSIsImMiOjF9)

## The model

The model is a star schema. `fct_encounters` (one row per visit) and `fct_claims` (one row per claim) are separate facts because they are at different grains; combining them would double-count cost. Both join to `dim_patient`, `dim_provider`, `dim_payer`, and a calculated `dim_date` (2016 to 2026, marked for time intelligence). `fct_conditions` holds the 3,482 condition records, linked to encounters by encounter ID and to `dim_condition` by condition code (kept as text). `mart_daily_encounters` is a pre-aggregated daily rollup for trend tiles.

## The three pages

1. **Executive Overview:** visits, costs, payer coverage, and the patient's share.
2. **Utilization & Payer Analysis:** compares visit types and payers and includes the encounter register.
3. **Encounter Details:** search by encounter ID and review the visit, its charges, and its linked conditions.

## How the filters behave

- **Claims follow service date and primary payer.** A claim counts in the year of its service date and under its primary payer, which can differ from the encounter's date and payer.
- **Filtering by encounter class does not change the claims count in the published report.** Its claims table has no encounter class, so the class filter narrows encounter numbers only. In the dbt model, `fct_claims` carries a matched `encounter_class` where the match is unambiguous, with `multiple_encounter_classes` where it is not.
- **2026 is partial through June 29, 2026.** Do not compare 2026 totals or year-over-year figures against full years without saying so.

## Measures

The report uses 21 DAX measures, listed in [dax/measures.dax](dax/measures.dax). Five repeat the MetricFlow definitions in `../models/marts/_semantic.yml`: Total Encounter Cost, Total Encounters, Average Cost per Encounter, Total Payer Coverage, and Payer Coverage Rate, with the same formulas, so Power BI and dbt report the same numbers for the same filters.

## Refresh the data

Export the marts to CSV from the repo root:

```bash
dbt build
python3 scripts/export_for_powerbi.py
```

This writes the eight CSVs to `powerbi/data/`: `dim_patient`, `dim_provider`, `dim_payer`, `dim_condition`, `fct_encounters`, `fct_claims`, `fct_conditions`, and `mart_daily_encounters`. `dim_date` is calculated in DAX and needs no file. Load the CSVs in Power BI Desktop, rebuild the star-schema relationships described above, add the measures from `dax/measures.dax`, and refresh. Confirm the totals: 5,769 encounters, 13,167 claims, $12,447,819.15 encounter cost, $9,229,561.51 payer coverage (74.1%), 3,482 condition records.

## Notes

- Data is synthetic (Synthea via Kaggle, see `../docs/data-source.md`): no real PHI, direct identifiers already dropped upstream.
- `powerbi/data/*.csv` is gitignored. The export script regenerates it from the built DuckDB marts.
