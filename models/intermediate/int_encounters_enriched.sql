-- One row per encounter with cost/coverage logic worked out in one place,
-- so every mart agrees on what encounter cost and patient responsibility mean.
select
    encounters.encounter_id,
    encounters.patient_id,
    encounters.provider_id,
    encounters.organization_id,
    encounters.payer_id,
    encounters.encounter_date,
    encounters.start_at,
    encounters.stop_at,
    encounters.encounter_class,
    encounters.encounter_description,
    encounters.reason_description,
    payers.payer_name,
    payers.ownership as payer_ownership,
    organizations.organization_name,
    providers.specialty as provider_specialty,
    encounters.base_encounter_cost,
    encounters.total_claim_cost,
    encounters.payer_coverage,
    encounters.total_claim_cost - encounters.payer_coverage as patient_responsibility,
    case when encounters.total_claim_cost > 0
        then encounters.payer_coverage / encounters.total_claim_cost
    end as coverage_rate
from {{ ref('stg_encounters') }} as encounters
left join {{ ref('stg_payers') }} as payers
    on encounters.payer_id = payers.payer_id
left join {{ ref('stg_organizations') }} as organizations
    on encounters.organization_id = organizations.organization_id
left join {{ ref('stg_providers') }} as providers
    on encounters.provider_id = providers.provider_id
