select
    cast(condition_id as integer) as condition_id,
    patient_id,
    encounter_id,
    cast(start_date as date) as start_date,
    cast(nullif(cast(stop_date as varchar), '') as date) as stop_date,
    condition_code,
    trim(condition_description) as condition_description
from {{ ref('raw_conditions') }}
