-- Financial totals must reconcile to the cent. These expected values
-- are asserted here, not just documented in the README, and dbt build
-- (locally and in GitHub Actions) fails on any cent-level mismatch.
with totals as (
    select
        count(*) as encounters,
        round(sum(total_claim_cost), 2) as total_cost,
        round(sum(payer_coverage), 2) as payer_coverage,
        round(sum(patient_responsibility), 2) as patient_responsibility
    from {{ ref('fct_encounters') }}
),
claims as (
    select
        count(*) as claims,
        round(sum(outstanding_amount), 2) as outstanding
    from {{ ref('fct_claims') }}
)
select * from totals cross join claims
where encounters != 5769
   or claims != 13167
   or abs(total_cost - 12447819.15) > 0.005
   or abs(payer_coverage - 9229561.51) > 0.005
   or abs(patient_responsibility - 3218257.64) > 0.005
   or abs(outstanding - 1014.62) > 0.005
