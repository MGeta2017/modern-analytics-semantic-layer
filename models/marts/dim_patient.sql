-- Current patient dimension, taken from the SCD2 snapshot.
select
    patient_id,
    birth_year,
    death_year,
    is_deceased,
    marital_status,
    race,
    ethnicity,
    gender,
    city,
    state,
    county,
    income,
    dbt_valid_from as effective_from
from {{ ref('snap_patients') }}
where dbt_valid_to is null
