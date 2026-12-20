-- Patient utilization cost must reconcile to the encounter fact.
with patients as (
    select sum(total_claim_cost) as cost from {{ ref('mart_patient_utilization') }}
),
fact as (
    select sum(total_claim_cost) as cost from {{ ref('fct_encounters') }}
)
select patients.cost as patient_cost, fact.cost as fact_cost
from patients cross join fact
where abs(patients.cost - fact.cost) > 0.005
