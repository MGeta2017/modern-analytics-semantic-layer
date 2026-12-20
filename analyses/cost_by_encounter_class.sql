-- Example analysis: encounter volume and cost by encounter class.
select
    encounter_class,
    count(*) as encounters,
    count(distinct patient_id) as patients,
    sum(total_claim_cost) as total_claim_cost,
    sum(payer_coverage) as payer_coverage,
    sum(patient_responsibility) as patient_responsibility
from {{ ref('fct_encounters') }}
group by encounter_class
order by total_claim_cost desc
