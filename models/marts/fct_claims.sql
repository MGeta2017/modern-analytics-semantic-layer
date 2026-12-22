{{ config(
    materialized='incremental',
    unique_key='claim_id',
    incremental_strategy='delete+insert',
    on_schema_change='append_new_columns'
) }}

-- Grain: one row per claim.
-- Claims arrive without an encounter_id, so encounter_class is matched
-- on patient + provider + service date. The class is only assigned
-- when exactly one distinct class matches; otherwise the claim is
-- labelled 'multiple_encounter_classes' rather than guessed. This
-- keeps the claim grain intact (no fan-out, no double counting) and
-- lets claims be filtered by encounter class where the match is
-- unambiguous.
with claims as (
    select * from {{ ref('stg_claims') }}
),

matched as (
    select
        c.claim_id,
        count(distinct e.encounter_class) as matched_classes,
        min(e.encounter_class) as only_class
    from claims c
    left join {{ ref('fct_encounters') }} e
        on e.patient_id = c.patient_id
        and e.provider_id = c.provider_id
        and e.encounter_date = c.service_date
    group by c.claim_id
),

current_claims as (
    select
        c.claim_id,
        c.patient_id,
        c.provider_id,
        c.primary_payer_id,
        c.diagnosis_code,
        c.service_date,
        c.status,
        c.outstanding_amount,
        c.claim_type,
        case
            when m.matched_classes = 1 then m.only_class
            when m.matched_classes > 1 then 'multiple_encounter_classes'
            else 'unmatched'
        end as encounter_class
    from claims c
    join matched m on m.claim_id = c.claim_id
)

-- Service date cannot tell us when a claim changed. Compare the final
-- projection so changes in the derived encounter class are included.
select * from current_claims
{% if is_incremental() %}
except
select
    claim_id, patient_id, provider_id, primary_payer_id, diagnosis_code,
    service_date, status, outstanding_amount, claim_type, encounter_class
from {{ this }}
{% endif %}
