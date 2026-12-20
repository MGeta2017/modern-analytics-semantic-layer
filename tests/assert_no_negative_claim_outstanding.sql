-- Outstanding claim amounts should never be negative.
select *
from {{ ref('fct_claims') }}
where outstanding_amount < 0
