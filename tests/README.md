# Test inventory

Every test runs in `dbt build`, locally and in GitHub Actions; a failure
fails the build.

| Test | Business rule enforced |
| --- | --- |
| `assert_financial_totals_reconcile.sql` | Encounter/claim counts and cost, coverage, patient responsibility, outstanding balance match the published totals to the cent |
| `assert_daily_encounters_reconciles.sql` | Daily mart cost reconciles to the encounter fact |
| `assert_patient_utilization_reconciles.sql` | Patient utilization mart cost reconciles to the encounter fact |
| `assert_coverage_within_claim_cost.sql` | Payer coverage never exceeds total claim cost |
| `assert_no_negative_claim_outstanding.sql` | Outstanding claim balance is never negative |
| `assert_one_current_patient_row.sql` | Exactly one current SCD Type 2 row per patient |
| `assert_no_duplicate_patient_history_rows.sql` | No duplicate patient-history versions |
| Generic tests in `_staging.yml` / `_marts.yml` | Uniqueness, not-null, relationships, accepted values |
| Enforced contract on `stg_claims` | Column names/types fail the build on unexpected schema change |
| `test_patient_history_city_change.py` | A city change with no new visit still creates a history version (CI step) |
