select
    patient_id,
    cast(birth_year as integer) as birth_year,
    cast(nullif(cast(death_year as varchar), '') as integer) as death_year,
    cast(is_deceased as boolean) as is_deceased,
    nullif(trim(cast(marital_status as varchar)), '') as marital_status,
    lower(trim(race)) as race,
    lower(trim(ethnicity)) as ethnicity,
    upper(trim(gender)) as gender,
    trim(city) as city,
    trim(state) as state,
    trim(county) as county,
    cast(healthcare_expenses as double) as healthcare_expenses,
    cast(healthcare_coverage as double) as healthcare_coverage,
    cast(income as double) as income,
    cast(updated_at as timestamp) as updated_at
from {{ ref('raw_patients') }}
