select
    organization_id,
    trim(organization_name) as organization_name,
    trim(city) as city,
    trim(state) as state
from {{ ref('raw_organizations') }}
