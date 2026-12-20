-- Payer coverage can never exceed total claim cost, and costs are non-negative.
select *
from {{ ref('fct_encounters') }}
where payer_coverage > total_claim_cost + 0.005
   or total_claim_cost < 0
   or payer_coverage < 0
   or patient_responsibility < -0.005
