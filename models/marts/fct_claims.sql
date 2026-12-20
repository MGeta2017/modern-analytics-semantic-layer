-- Grain: one row per claim.
select
    claim_id,
    patient_id,
    provider_id,
    primary_payer_id,
    diagnosis_code,
    service_date,
    status,
    outstanding_amount,
    claim_type
from {{ ref('stg_claims') }}
