# Modern Healthcare Analytics Engineering & Semantic Layer

I built this report to explore where healthcare spending goes and how much of it payers cover. I used synthetic Synthea data, modeled visits, claims, and conditions in dbt and DuckDB, and built three Power BI pages. You can start with the overall cost, compare visit types, and look up a single encounter to see what the payer covered and what the patient owed.

Languages and tools: SQL, Python, dbt, DuckDB, Snowflake-compatible, Power BI, DAX, Power Query, TMDL, YAML, GitHub Actions.

## Interactive Power BI Dashboard

I built this dashboard to explore healthcare utilization, encounter costs,
payer coverage, and patient financial responsibility using synthetic
healthcare data.

The report allows users to explore 5,769 encounters, 13,167 claims,
and $12.45 million in healthcare costs across three interactive pages.

### Report Pages

- **Executive Overview** — Key healthcare utilization and financial metrics.
- **Utilization & Payer Analysis** — Encounter trends, payer coverage, and cost distribution.
- **Encounter Details** — Individual encounter records and financial breakdowns.

### Explore the Live Dashboard

[View Interactive Power BI Report](https://app.powerbi.com/view?r=eyJrIjoiMjVlMDljZjItM2E5ZS00YjliLWI1MDUtNTg1NDZmMGMyNmI4IiwidCI6IjU2NTQ0MmFkLTQ4NDEtNDZjOS05NGI2LTkyNDNlYzhiMzQ2ZSIsImMiOjF9)

No sign-in required. Click the preview below to explore the report.

[![Healthcare Analytics Dashboard](powerbi/preview/executive-overview.png)](https://app.powerbi.com/view?r=eyJrIjoiMjVlMDljZjItM2E5ZS00YjliLWI1MDUtNTg1NDZmMGMyNmI4IiwidCI6IjU2NTQ0MmFkLTQ4NDEtNDZjOS05NGI2LTkyNDNlYzhiMzQ2ZSIsImMiOjF9)

![Utilization & Payer Analysis page in Power BI](powerbi/preview/utilization-payer-analysis.png)

![Encounter Details page in Power BI](powerbi/preview/encounter-details.png)

## Business problem

Healthcare organizations often receive data from multiple systems, resulting in inconsistent metric definitions, duplicate records, data quality issues, and inaccurate financial reporting. Differences in data granularity between patient encounters and claims can also lead to double counting and unreliable analytics.

The challenge was to build a centralized, reliable analytics platform that standardizes healthcare data, automates data validation, maintains historical records, and provides consistent business metrics across reporting tools.

Design and implement an end-to-end analytics engineering solution that transforms raw healthcare data into trusted, reusable, and dashboard-ready datasets using modern data modeling, automated testing, and semantic layer best practices.

## Key business insights

Inpatient encounters accounted for just 1% of total visits but represented 13.1% of total healthcare costs, with an average cost of $28,101 per encounter. This highlights the financial impact of higher-cost care settings.

| Business Metric | Result |
| --- | --- |
| Total Patients | 113 |
| Total Encounters | 5,769 |
| Total Claims | 13,167 |
| Total Encounter Cost | $12,447,819.15 |
| Total Payer Coverage | $9,229,561.51 |
| Payer Coverage Rate | 74.1% |
| Average Cost per Encounter | $2,157.71 |
| Outstanding Claim Balance | $1,014.62 |

All financial results are based on synthetic healthcare data.

The sample has 113 patients, 102 of them with visits, 5,769 encounters, and 13,167 claims between January 2016 and June 29, 2026. Payers covered $9,229,561.51 of the total encounter cost, leaving $3,218,257.64 as patient responsibility.

These are results from a synthetic sample, so I read them as a demonstration of the modeling and reporting, not as findings about real healthcare spending. 2026 is also a partial year in this data — it runs through June 29, 2026 — so 2026 totals are not comparable to full years.

### How to read the filters

- **Claims follow service date and primary payer.** A claim is counted in the year of its service date and under its primary payer, which is not always the same as the encounter's date and payer.
- **Filtering by encounter class does not change the claims count.** Encounters and claims are separate fact tables, and claims have no encounter class, so the class filter narrows the encounter numbers but leaves the claim count as it is.
- **2026 is partial through June 29, 2026.** Treat it as a partial year in any trend or year-over-year comparison.

## Architecture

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
Matching Power BI Semantic Model
           ↓
Dashboards & Self-Service Analytics
```

More detail: [architecture](docs/architecture.md), [semantic layer](docs/semantic-layer.md), [Power BI layer](powerbi/README.md).

## Technology stack

- Analytics Engineering: dbt Core, MetricFlow
- Programming: SQL, Python
- Data Warehouse: DuckDB, with documented Snowflake migration approach
- Data Modeling: Star Schema, Dimensional Modeling, SCD Type 2
- Business Intelligence: Power BI, DAX, Power Query, TMDL
- DevOps: Git, GitHub Actions, Continuous Integration
- Data Quality: dbt Tests, Data Validation, Reconciliation

The project runs on DuckDB so anyone can clone it and build it without an account. The model SQL uses portable constructs, so Snowflake is a migration option — see [docs/snowflake-notes.md](docs/snowflake-notes.md) — but it has not been tested against a Snowflake account.

## Data modeling and semantic layer

The main modeling decision was to keep **encounters and claims as separate fact tables**. They are at different grains — one row per visit versus one row per claim, and a visit can have several claims — so putting them in one table would double-count costs. Each fact joins to shared dimensions (patient, provider, payer, and a calculated date table), which is what makes the filters behave consistently. Conditions are their own fact table as well, linked to encounters by encounter ID, with condition codes kept as text because the codes are larger than a 32-bit integer. A daily rollup mart is included for fast trend tiles.

Patient history is maintained with SCD Type 2 snapshots in dbt.

The same headline metrics are defined in two places, on purpose:

- **MetricFlow** (`models/marts/_semantic.yml`) defines five metrics in dbt: total encounter cost, total encounters, average cost per encounter, total payer coverage, and payer coverage rate.
- **Power BI DAX** repeats those five as measures — same names, same formulas — and adds the calculations only the report needs. The Power BI project included in this repo has 21 DAX measures in total, listed in [powerbi/dax/measures.dax](powerbi/dax/measures.dax).

| Challenge | Solution |
| --- | --- |
| Duplicate financial calculations | Separate fact tables with clearly defined grain |
| Inconsistent KPI definitions | Centralized MetricFlow semantic layer |
| Historical patient attribute changes | SCD Type 2 snapshots |
| Data quality inconsistencies | Automated dbt validation tests |
| Financial reporting discrepancies | Fact-to-mart reconciliation |
| Repeated transformation logic | Modular and reusable dbt models |
| Deployment reliability | Automated GitHub Actions CI workflows |

## Data quality and testing

dbt tests check uniqueness, referential integrity, accepted values, and reconciliation between the facts and the marts, so a number on the dashboard can be traced back to the model that produced it.

- Processed and modeled 18,936 encounter and claim records.
- Developed reusable analytical datasets supporting healthcare and financial reporting.
- Established centralized business metrics across analytics and reporting layers.
- Implemented automated financial reconciliation to the cent.
- Enabled historical patient attribute tracking through SCD Type 2.
- Automated data quality testing and model validation.

Checks the exported data should reproduce:

| Check | Expected result |
| --- | --- |
| Patients and visits | 113 patients, 102 with visits, 5,769 encounters |
| Claims | 13,167 |
| Encounter cost | $12,447,819.15 |
| Payer coverage | $9,229,561.51, or 74.15% |
| Patient responsibility | $3,218,257.64 |
| Conditions | 3,482 records linked to 2,104 encounters |
| Inpatient | 58 visits, $1,629,844.73 in cost |
| 2020 and Ambulatory | 271 visits and $530,089.35 in cost |

## CI/CD

[![dbt CI](https://github.com/MGeta2017/modern-analytics-semantic-layer/actions/workflows/dbt-ci.yml/badge.svg?branch=main)](https://github.com/MGeta2017/modern-analytics-semantic-layer/actions/workflows/dbt-ci.yml)

Git-based version control and automated continuous integration using GitHub Actions. Automated dbt model execution, snapshot processing, testing, and documentation generation, with automated validation for code changes and pull requests.

## Setup instructions

You need Python and dbt with the DuckDB adapter. From the repo root:

```bash
pip install -r requirements.txt
dbt build
python3 scripts/export_for_powerbi.py
```

`dbt build` builds the staging, intermediate, and mart models in DuckDB and runs the tests. The export script then writes the eight CSVs the Power BI model loads into `powerbi/data/`: `dim_patient`, `dim_provider`, `dim_payer`, `dim_condition`, `fct_encounters`, `fct_claims`, `fct_conditions`, and `mart_daily_encounters`. The date table is calculated in DAX, so it needs no file.

### Power BI

The published report has three pages: Executive Overview, Utilization & Payer Analysis, and Encounter Details. Explore it live using the link at the top of this README — no sign-in required. An embedded version is at `docs/powerbi.html`.

The Power BI project in this repo is at `powerbi/HealthcareAnalytics.pbip` — the semantic model in TMDL (9 tables, 12 relationships, 21 DAX measures). Details are in [powerbi/README.md](powerbi/README.md).

To open the included project:

1. In Power BI Desktop, turn on the preview features first: File > Options and settings > Options > Preview features > "Power BI Project (.pbip) save option", "Store semantic model using TMDL format", and "Store reports using enhanced metadata format (PBIR)". Restart Desktop after enabling them.
2. Open `powerbi/HealthcareAnalytics.pbip`.
3. Point the model at your exported CSVs: Home > Transform data > Manage Parameters > `DataFolder` > set it to the full path of the `powerbi/data` folder on your machine, then Home > Refresh.

### Repository layout

```text
models/staging/        one cleaned model per source table
models/intermediate/   joined and enriched models
models/marts/          dimension/fact tables and MetricFlow definitions
seeds/                 synthetic source data
tests/                 reconciliation and business-rule checks
scripts/               data download, Power BI export, dashboard build
powerbi/               Power BI project, DAX reference, previews
docs/                  architecture, data source, semantic layer notes
```

## Data source and licensing

The project uses synthetic healthcare data generated through Synthea and sourced from Kaggle.

- 113 patients
- 5,769 encounters
- 13,167 claims
- 219 providers
- 10 payers
- Healthcare organizations
- Medical conditions

Direct patient identifiers were removed during data preparation. There are no real patients in this project and no PHI. Source, license terms, and citation are in [docs/data-source.md](docs/data-source.md).

## Production scalability and future enhancements

- Snowflake cloud data warehouse deployment.
- Incremental dbt models and merge strategies.
- Dynamic Row-Level Security (RLS).
- Automated source freshness monitoring and alerting.
- Incremental Power BI refresh.
- Data contracts and schema evolution management.
- AI-powered natural-language analytics.

## Business value

The project demonstrates how modern analytics engineering practices can improve data consistency, prevent reporting discrepancies, automate quality controls, and enable reliable self-service analytics. It provides a reusable architecture for healthcare reporting, financial analysis, operational monitoring, and future cloud deployment.
