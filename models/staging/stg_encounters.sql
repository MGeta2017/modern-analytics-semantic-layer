select
    encounter_id,
    patient_id,
    organization_id,
    provider_id,
    payer_id,
    cast(start_at as timestamp) as start_at,
    cast(stop_at as timestamp) as stop_at,
    cast(start_at as date) as encounter_date,
    lower(trim(encounter_class)) as encounter_class,
    encounter_code,
    trim(encounter_description) as encounter_description,
    cast(base_encounter_cost as double) as base_encounter_cost,
    cast(total_claim_cost as double) as total_claim_cost,
    cast(payer_coverage as double) as payer_coverage,
    nullif(cast(reason_code as varchar), '') as reason_code,
    nullif(trim(reason_description), '') as reason_description
from {{ ref('raw_encounters') }}
