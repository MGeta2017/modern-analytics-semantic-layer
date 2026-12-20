-- Daily encounter cost must reconcile to the encounter fact.
with daily as (
    select sum(total_claim_cost) as cost from {{ ref('mart_daily_encounters') }}
),
fact as (
    select sum(total_claim_cost) as cost from {{ ref('fct_encounters') }}
)
select daily.cost as daily_cost, fact.cost as fact_cost
from daily cross join fact
where abs(daily.cost - fact.cost) > 0.005
