-- Full SCD Type 2 patient history with an is_current flag.
select
    patient_id,
    marital_status,
    race,
    ethnicity,
    gender,
    city,
    state,
    is_deceased,
    dbt_valid_from as effective_from,
    dbt_valid_to as effective_to,
    dbt_valid_to is null as is_current
from {{ ref('snap_patients') }}
