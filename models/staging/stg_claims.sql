select
    claim_id,
    patient_id,
    provider_id,
    nullif(cast(primary_payer_id as varchar), '') as primary_payer_id,
    nullif(cast(diagnosis_code as varchar), '') as diagnosis_code,
    cast(service_date as timestamp) as service_at,
    cast(service_date as date) as service_date,
    upper(trim(status)) as status,
    cast(outstanding_amount as double) as outstanding_amount,
    cast(claim_type as integer) as claim_type
from {{ ref('raw_claims') }}
