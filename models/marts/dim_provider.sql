select provider_id, organization_id, gender, specialty, city, state
from {{ ref('stg_providers') }}
