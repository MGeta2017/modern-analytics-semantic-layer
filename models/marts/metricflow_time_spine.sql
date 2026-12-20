-- Daily time spine required by the semantic layer (MetricFlow).
select cast(date_day as date) as date_day
from {{ ref('raw_date_spine') }}
