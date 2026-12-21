-- Condition fact. Grain is one row per condition occurrence recorded
-- during an encounter. Rows match a visit by encounter_id (never by
-- date or code): start_date is when the condition started and differs
-- from the encounter date on some records. condition_code stays text
-- and joins to dim_condition; patient_id joins to dim_patient.
select
    condition_id,
    patient_id,
    encounter_id,
    cast(condition_code as varchar) as condition_code,
    start_date,
    stop_date
from {{ ref('stg_conditions') }}
order by condition_id
