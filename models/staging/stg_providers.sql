select
    provider_id,
    organization_id,
    upper(trim(gender)) as gender,
    trim(specialty) as specialty,
    trim(city) as city,
    trim(state) as state
from {{ ref('raw_providers') }}
