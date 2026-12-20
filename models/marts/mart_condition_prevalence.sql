-- How often each condition was recorded, and for how many distinct patients.
select
    condition_code,
    condition_description,
    count(*) as condition_records,
    count(distinct patient_id) as patients,
    count(distinct encounter_id) as encounters,
    min(start_date) as first_recorded_date,
    max(start_date) as last_recorded_date
from {{ ref('stg_conditions') }}
group by condition_code, condition_description
