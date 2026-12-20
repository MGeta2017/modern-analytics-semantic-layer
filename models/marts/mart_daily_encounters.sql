-- Daily encounter volume and cost by encounter class, for dashboarding.
select
    encounter_date,
    encounter_class,
    count(*) as encounters,
    count(distinct patient_id) as patients,
    sum(total_claim_cost) as total_claim_cost,
    sum(payer_coverage) as payer_coverage,
    sum(patient_responsibility) as patient_responsibility,
    case when count(*) > 0 then sum(total_claim_cost) / count(*) end
        as average_cost_per_encounter
from {{ ref('fct_encounters') }}
group by encounter_date, encounter_class
