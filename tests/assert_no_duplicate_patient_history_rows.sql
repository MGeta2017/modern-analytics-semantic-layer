-- No duplicate history versions: one row per patient per effective_from,
-- and a closed row must end after it starts.
select patient_id, effective_from, count(*) as versions
from {{ ref('dim_patient_history') }}
group by patient_id, effective_from
having count(*) > 1

union all

select patient_id, effective_from, count(*) as versions
from {{ ref('dim_patient_history') }}
where effective_to is not null
  and effective_to <= effective_from
group by patient_id, effective_from
