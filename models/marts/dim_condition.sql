-- Condition dimension. Grain is one row per condition code.
-- Codes are SNOMED identifiers, kept as text (some exceed 32-bit
-- integers); the unique test on condition_code in _marts.yml fails the
-- build if one code ever arrives with two descriptions.
select distinct
    cast(condition_code as varchar) as condition_code,
    trim(condition_description) as condition_description
from {{ ref('stg_conditions') }}
order by condition_description
