select tenant_id, source_id as id, change_id, updated_at,
    (payload->>'hours')::integer as hours
from {{ ref('current_records') }}
where entity='sla_rules'
