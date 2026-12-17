select tenant_id, source_id as id, change_id, updated_at,
    (payload->>'name')::text as name
from {{ ref('current_records') }}
where entity='intervention_types'
