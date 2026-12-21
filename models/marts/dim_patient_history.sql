-- Full SCD Type 2 patient history with an is_current flag.
-- The snapshot uses dbt's check strategy on patient attributes (see
-- snapshots/_snapshots.yml), so effective_from is when a change was
-- first observed by a snapshot run -- not an encounter date. A city
-- change with no new visit is still captured; see
-- tests/test_patient_history_city_change.py.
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
