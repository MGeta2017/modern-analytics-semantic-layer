select
    payer_id,
    trim(payer_name) as payer_name,
    trim(ownership) as ownership
from {{ ref('raw_payers') }}
