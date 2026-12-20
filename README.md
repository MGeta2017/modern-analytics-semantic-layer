# Modern Analytics Engineering & Semantic Layer — Healthcare

An enterprise-level, runnable dbt project that turns synthetic healthcare data
(patients, encounters, conditions, claims, providers, organizations,
payers) into tested, dashboard-ready marts with a defined semantic layer.
It runs locally on DuckDB, and the SQL is written to port to Snowflake
with only profile changes (see `docs/snowflake-notes.md`).

## Data

The seeds are a sampled, de-identified slice of the Kaggle dataset
**"100 Sample Synthetic Patient Records"**, generated with **Synthea™**
(The MITRE Corporation). The patients are fictional: there is **no real
PHI** in this repo, and direct identifiers (names, SSN, address, exact
birth/death dates) are dropped by the download script even so. Source,
license terms, citation, and sampling rules are documented in
[`docs/data-source.md`](docs/data-source.md). To rebuild the seeds from
Kaggle (public endpoint, no account needed):

```bash
python3 scripts/download_data.py
```

The committed seeds cover 113 synthetic patients and 5,769 encounters
from 2016-01-01 onward, so `dbt build` also works fully offline.

## Why this project

Healthcare reporting breaks down when every dashboard defines encounter
cost, payer coverage, and patient responsibility a little differently.
This project shows the pattern I use to prevent that: clean the raw data
once in staging, work out shared business logic once in the intermediate
layer, publish a focused set of marts, and define the headline metrics in
one semantic layer so tools like Power BI all read the same numbers.

## Architecture

```text
seeds (raw_*)            sampled Synthea CSVs (see docs/data-source.md)
  |
  v
staging (stg_*)          type casting, trimming, renaming; one model per source
  |
  v
intermediate (int_*)     shared logic: encounter cost/coverage, patient summary
  |
  +--> snapshot          SCD Type 2 patient history (snap_patients)
  |
  v
marts                    dim_patient, dim_provider, dim_organization,
                         dim_payer, fct_encounters, fct_claims,
                         mart_daily_encounters, mart_patient_utilization,
                         mart_condition_prevalence
  |
  v
semantic layer           MetricFlow semantic model + metrics
                         (total_encounter_cost, total_encounters,
                          average_cost_per_encounter, payer_coverage_rate)
```

More detail is in `docs/architecture.md`, and the metric definitions are
explained in `docs/semantic-layer.md`.

## How to run

Requires Python 3.10+.

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

export DBT_PROFILES_DIR=.
dbt build      # seed, snapshot, run, and test in dependency order
dbt docs generate && dbt docs serve   # browse lineage and docs
```

`dbt build` runs seeds, the SCD Type 2 snapshot, models, and tests in
DAG order. The individual commands (`dbt seed`, `dbt snapshot`,
`dbt run`, `dbt test`) also work once staging models exist.

## What is tested

- Uniqueness and not-null on every primary key.
- Referential integrity from encounters/conditions/claims to patients,
  providers, organizations, and payers.
- Accepted values for encounter class, gender, race, ethnicity, payer
  ownership, and claim status.
- Reconciliation: daily encounter cost and per-patient utilization cost
  both tie back to the encounter fact, to the cent.
- Payer coverage never exceeds total claim cost, costs and outstanding
  claim amounts are never negative, and exactly one current SCD2 row
  exists per patient.

## Design decisions

- **Patient responsibility is defined once** in `int_encounters_enriched`
  as total claim cost minus payer coverage, so no dashboard re-derives it.
- **Patient history is kept with an SCD Type 2 snapshot.** Attribute
  changes create a new history row instead of overwriting, so
  point-in-time reporting stays possible. `dim_patient` exposes the
  current row; `dim_patient_history` exposes the full history.
- **De-identification happens before commit.** The download script drops
  direct identifiers from the synthetic source; the repo never contains
  names, SSNs, addresses, or exact birth/death dates.
- **DuckDB locally, Snowflake in production.** DuckDB makes the project
  runnable anywhere with no account or warehouse cost. The models avoid
  DuckDB-only SQL; the profile is the main change for Snowflake.

## CI

GitHub Actions (`.github/workflows/dbt-ci.yml`) installs dbt, then runs
seed, snapshot, run, test, and docs generation on every push and pull
request. A change that breaks a model or a test fails the build before
it can merge.

## Project layout

```text
models/staging/       stg_patients, stg_providers, stg_organizations,
                      stg_payers, stg_encounters, stg_conditions, stg_claims
models/intermediate/  int_encounters_enriched, int_patient_summary
models/marts/         dimensions, facts, reporting marts, semantic layer
snapshots/            snap_patients (SCD Type 2)
seeds/                sampled, de-identified Synthea data
scripts/              download_data.py (rebuild seeds from Kaggle)
tests/                singular reconciliation tests
analyses/             example ad-hoc analysis
docs/                 architecture, semantic layer, Snowflake notes, data source
```

**Languages and tools:** SQL, Python, dbt, DuckDB, Snowflake-compatible, YAML, GitHub Actions. The architecture and patterns are enterprise-level, while the committed data is a disclosed synthetic sample (113 patients, 
