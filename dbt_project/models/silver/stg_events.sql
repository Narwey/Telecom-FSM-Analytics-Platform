select tenant_id, source_id as id, change_id, updated_at,
    (payload->>'ticket_id')::bigint as ticket_id,
    (payload->>'sequence')::integer as sequence,
    initcap(trim((payload->>'status')::text)) as status,
    (payload->>'event_at')::timestamptz as event_at
from {{ ref('current_records') }}
where entity='events'
