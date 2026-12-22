# Healthcare Analytics Engineering & Semantic Layer

## Project Overview

I built this end-to-end healthcare analytics project to understand how healthcare costs vary across encounter types, how much payers cover, and how much financial responsibility remains with patients.

Using Python, SQL, dbt, and DuckDB, I developed a dimensional data warehouse with automated data quality checks, financial reconciliation, and historical patient tracking. I defined reusable business metrics with MetricFlow and built a three-page interactive Power BI report.

The project analyzes 5,769 encounters, 13,167 claims, and $12.45 million in synthetic healthcare costs.

## Interactive Power BI Dashboard

[View Interactive Power BI Report](https://app.powerbi.com/view?r=eyJrIjoiMjVlMDljZjItM2E5ZS00YjliLWI1MDUtNTg1NDZmMGMyNmI4IiwidCI6IjU2NTQ0MmFkLTQ4NDEtNDZjOS05NGI2LTkyNDNlYzhiMzQ2ZSIsImMiOjF9)

No sign-in required. Click the preview below to explore the report.

[![Healthcare Analytics Dashboard](powerbi/preview/executive-overview.png)](https://app.powerbi.com/view?r=eyJrIjoiMjVlMDljZjItM2E5ZS00YjliLWI1MDUtNTg1NDZmMGMyNmI4IiwidCI6IjU2NTQ0MmFkLTQ4NDEtNDZjOS05NGI2LTkyNDNlYzhiMzQ2ZSIsImMiOjF9)

The report has three interactive pages.

- **Executive Overview**: Track patients, encounters, claims, and costs. Compare quarterly visit trends and see how payers and patients share costs.
- **Utilization & Payer Analysis**: Compare visit volume by encounter class and costs by payer, then review individual visits in the encounter register.
- **Encounter Details**: Look up an encounter by ID or filter by visit date to review the reason for the visit, charges, payer coverage, patient share, and linked conditions.

<p>
  <img src="powerbi/preview/utilization-payer-analysis.png" alt="Utilization and Payer Analysis" width="49%">
  <img src="powerbi/preview/encounter-details.png" alt="Encounter Details" width="49%">
</p>

An embedded version is at `docs/powerbi.html`.

## Key Business Insights

Inpatient visits accounted for only 1% of encounters but represented 13.1% of total healthcare costs. Inpatient encounters had an average cost of $28,101 per encounter. This highlights the financial impact of higher-cost care settings.

- **Total Patients:** 113 (102 with visits)
- **Total Encounters:** 5,769
- **Total Claims:** 13,167
- **Total Encounter Cost:** $12,447,819.15
- **Total Payer Coverage:** $9,229,561.51
- **Payer Coverage Rate:** 74.1%
- **Average Cost per Encounter:** $2,157.71
- **Outstanding Claim Balance:** $1,014.62

All financial results are based on synthetic healthcare data. The sample covers January 2016 through June 29, 2026, so 2026 is a partial year and is not comparable to full years.

### How to read the filters

- **Claims follow service date and primary payer.** A claim is counted in the year of its service date and under its primary payer, which is not always the same as the encounter's date and payer.
- **Claims carry an encounter class in the dbt model where the match is unambiguous.** Claims arrive without an encounter ID, so `fct_claims` matches patient + provider + service date and assigns the class only when exactly one class matches. Multiple classes are flagged as `multiple_encounter_classes`, and claims without a match are marked `unmatched`. The published Power BI report does not use that column yet, so its encounter class filter narrows encounter numbers only.

## Business Problem

This project models a common healthcare problem: understanding how costs vary across encounter types, how much payers cover, and how much financial responsibility remains with patients.

Using synthetic healthcare data from Synthea, I built an analytics solution that transforms raw patient, encounter, claims, and condition records into tested, reusable data models and an interactive Power BI report.

The goal is to provide consistent metrics, improve data quality, and make it easier to analyze utilization, costs, payer coverage, outstanding claims, and patient responsibility.

## Solution Architecture

```text
Synthetic Healthcare Data
           ↓
Python Data Preparation
           ↓
DuckDB Data Warehouse
           ↓
dbt Staging Layer
           ↓
dbt Intermediate Layer
           ↓
Dimensional Models & Data Marts
           ↓
MetricFlow Semantic Layer
           ↓
Power BI Semantic Model
           ↓
Dashboards & Self-Service Analytics
```

More detail: [architecture](docs/architecture.md), [semantic layer](docs/semantic-layer.md), [Power BI layer](powerbi/README.md).

## Technology Stack

- Analytics Engineering: dbt Core, MetricFlow
- Programming: SQL, Python
- Data Warehouse: DuckDB, with documented Snowflake migration approach
- Data Modeling: Star Schema, Dimensional Modeling, SCD Type 2
- Business Intelligence: Power BI, DAX
- DevOps: Git, GitHub Actions, Continuous Integration
- Data Quality: dbt Tests, Data Validation, Reconciliation

The project runs on DuckDB so anyone can clone it and build it without an account. The model SQL uses portable constructs, so Snowflake is a migration option (see [docs/snowflake-notes.md](docs/snowflake-notes.md)), but it has not been tested against a Snowflake account.

## Dimensional Modeling and Semantic Layer

Encounters, claims, and conditions are separate fact tables joined to shared patient, provider, payer, and date dimensions, with a daily rollup mart for trend reporting. MetricFlow (`models/marts/_semantic.yml`) defines 16 governed metrics, and the Power BI DAX measures use the same definitions for the headline metrics; see [powerbi/dax/measures.dax](powerbi/dax/measures.dax).

![Power BI model diagram](powerbi/preview/model-diagram.png)

### Engineering Decisions

- **Separate fact tables:** Prevent double counting across different data grains.
- **[Incremental claims processing](docs/design-decisions.md)**: Each run compares the full snapshot with stored claims and writes only new or changed rows, even when the service date is years old.
- **SCD Type 2:** Preserve historical patient attributes.
- **MetricFlow:** Standardize reusable business metric definitions.
- **Data contracts:** Detect unexpected changes to the model's output columns or data types.
- **Financial reconciliation:** Maintain consistency between source facts and reporting marts.
- **DuckDB:** Enable reproducible local development without cloud infrastructure costs.

## Data Quality and Financial Reconciliation

dbt tests check uniqueness, referential integrity, accepted values, and reconciliation between the facts and the marts. An enforced data contract on `stg_claims` fails the build on unexpected changes to the model's output columns or data types. Financial totals are asserted to the cent in `dbt build`, so a mismatch fails CI. See [tests/README.md](tests/README.md) for the test inventory.

Checks the exported data should reproduce:

- **Patients and visits:** 113 patients, 102 with visits, 5,769 encounters
- **Claims:** 13,167
- **Encounter cost:** $12,447,819.15
- **Payer coverage:** $9,229,561.51, or 74.1%
- **Patient responsibility:** $3,218,257.64
- **Conditions:** 3,482 records linked to 2,104 encounters
- **Inpatient:** 58 visits, $1,629,844.73 in cost
- **2020 ambulatory encounters:** 271 visits in calendar year 2020 with encounter class Ambulatory, totaling $530,089.35 in cost

## Continuous Integration

[![dbt CI](https://github.com/MGeta2017/modern-analytics-semantic-layer/actions/workflows/dbt-ci.yml/badge.svg?branch=main)](https://github.com/MGeta2017/modern-analytics-semantic-layer/actions/workflows/dbt-ci.yml)

GitHub Actions runs the dbt build (models, snapshot, and tests, including the financial reconciliation checks) on code changes and pull requests.

## Local Setup and Reproduction

You need Python and dbt with the DuckDB adapter. From the repo root:

```bash
pip install -r requirements.txt
dbt build
python3 scripts/export_for_powerbi.py
```

Or use the Makefile: `make build`, `make test`, `make export`.

`dbt build` builds the staging, intermediate, and mart models in DuckDB and runs the tests. The export script then writes the eight CSVs the Power BI model loads into `powerbi/data/`: `dim_patient`, `dim_provider`, `dim_payer`, `dim_condition`, `fct_encounters`, `fct_claims`, `fct_conditions`, and `mart_daily_encounters`. The date table is calculated in DAX, so it needs no file.

## Repository Structure

```text
models/staging/        one cleaned model per source table
models/intermediate/   joined and enriched models
models/marts/          dimension/fact tables and MetricFlow definitions
seeds/                 synthetic source data
snapshots/             SCD Type 2 patient history
tests/                 reconciliation and business-rule checks
scripts/               data download and Power BI export
powerbi/               DAX measures and dashboard screenshot
docs/                  architecture, data source, semantic layer notes
```

## Data Source and Licensing

The project uses synthetic healthcare data generated through Synthea and sourced from Kaggle, covering patients, encounters, claims, providers, payers, healthcare organizations, and medical conditions.

Direct patient identifiers were removed during data preparation. There are no real patients in this project and no PHI. Source, license terms, and citation are in [docs/data-source.md](docs/data-source.md). Code is licensed under the [LICENSE](LICENSE) file.

## Future Enhancements

The current implementation runs locally on DuckDB and processes 18,936 encounter and claim records (5,769 encounters plus 13,167 claims) without requiring a cloud warehouse account.

- Enable AI-assisted natural-language querying of governed healthcare metrics.
