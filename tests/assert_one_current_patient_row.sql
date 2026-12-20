-- SCD2 history must have exactly one current row per patient.
select patient_id, count(*) as current_rows
from {{ ref('dim_patient_history') }}
where is_current
group by patient_id
having count(*) <> 1
