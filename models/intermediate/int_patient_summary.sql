-- Per-patient utilization and cost summary over the sampled encounters.
select
    patient_id,
    count(*) as total_encounters,
    count(distinct provider_id) as distinct_providers,
    count(distinct organization_id) as distinct_organizations,
    sum(case when encounter_class = 'inpatient' then 1 else 0 end) as inpatient_encounters,
    sum(case when encounter_class = 'emergency' then 1 else 0 end) as emergency_encounters,
    min(encounter_date) as first_encounter_date,
    max(encounter_date) as last_encounter_date,
    sum(total_claim_cost) as total_claim_cost,
    sum(payer_coverage) as payer_coverage,
    sum(patient_responsibility) as patient_responsibility
from {{ ref('int_encounters_enriched') }}
group by patient_id
