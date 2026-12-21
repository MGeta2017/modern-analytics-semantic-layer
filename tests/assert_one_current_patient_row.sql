-- SCD2 history must have exactly one current row per patient.
-- Starting from every staged patient (not from the history itself) so
-- this catches both failure shapes: duplicate current rows AND a
-- patient with no current history row at all.
select
    patients.patient_id,
    count(history.patient_id) as current_rows
from {{ ref('stg_patients') }} as patients
left join {{ ref('dim_patient_history') }} as history
    on history.patient_id = patients.patient_id
    and history.is_current
group by patients.patient_id
having count(history.patient_id) <> 1
