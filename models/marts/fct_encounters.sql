-- Grain: one row per encounter.
select
    encounter_id,
    patient_id,
    provider_id,
    organization_id,
    payer_id,
    encounter_date,
    encounter_class,
    encounter_description,
    reason_description,
    payer_name,
    payer_ownership,
    base_encounter_cost,
    total_claim_cost,
    payer_coverage,
    patient_responsibility,
    coverage_rate
from {{ ref('int_encounters_enriched') }}
