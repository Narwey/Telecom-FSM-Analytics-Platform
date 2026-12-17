select tenant_id, source_id as id, change_id, updated_at,
    (payload->>'name')::text as name,
    (payload->>'region_id')::text as region_id
from {{ ref('current_records') }}
where entity='technicians'
