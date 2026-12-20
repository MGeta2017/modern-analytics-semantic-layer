# Architecture

## Layers

**Seeds (`raw_*`)** stand in for source system extracts. Here they are a
sampled, de-identified slice of the Kaggle Synthea synthetic patient
dataset (see `docs/data-source.md`); in production these tables would
land from an EHR/claims ingestion tool or ELT loader.

**Staging (`stg_*`)** does the boring, essential work: cast types, trim
and standardise text, rename columns to a consistent convention. One
staging model per source table, no joins, no business rules. If a source
changes its format, staging is the only layer that should need to change.

**Intermediate (`int_*`)** holds logic shared by more than one mart.
`int_encounters_enriched` is where encounter cost is defined: base cost,
total claim cost, payer coverage, patient responsibility
(total minus coverage), and coverage rate, enriched with payer,
organization, and provider attributes. `int_patient_summary` summarises
utilization and cost per patient.

**Snapshot (`snap_patients`)** keeps SCD Type 2 history for patients
using dbt's timestamp strategy on `updated_at`. When a tracked attribute
changes, the old row is closed with `dbt_valid_to` and a new current row
is opened.

**Marts** are the tables dashboards read:

| Model | Grain | Purpose |
| --- | --- | --- |
| `dim_patient` | one row per patient | current patient attributes |
| `dim_patient_history` | one row per patient version | point-in-time attributes |
| `dim_provider` | one row per provider | provider attributes |
| `dim_organization` | one row per organization | organization attributes |
| `dim_payer` | one row per payer | payer attributes |
| `fct_encounters` | one row per encounter | encounter cost/coverage detail |
| `fct_claims` | one row per claim | claim status and outstanding amount |
| `mart_daily_encounters` | one row per day and encounter class | daily volume/cost reporting |
| `mart_patient_utilization` | one row per patient | sampled-window utilization and cost |
| `mart_condition_prevalence` | one row per condition | condition counts and distinct patients |

## Data quality

Schema tests guard keys, relationships, and accepted values. Singular
tests in `tests/` guard the numbers: the daily and per-patient marts
reconcile to the encounter fact, payer coverage never exceeds total
claim cost, outstanding claim amounts are never negative, and the SCD2
history has exactly one current row per patient. CI runs all of it on
every change.

## Trying the SCD2 snapshot

1. Run `dbt build`.
2. Change one patient's `city` in `seeds/raw_patients.csv` and set its
   `updated_at` to a later timestamp.
3. Run `dbt seed && dbt snapshot && dbt run` again.
4. `dim_patient_history` now has two rows for that patient: the old city
   closed out, the new city current.
