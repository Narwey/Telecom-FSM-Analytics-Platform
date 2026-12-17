select tenant_id, source_id as id, change_id, updated_at,
    (payload->>'ticket_id')::bigint as ticket_id,
    (payload->>'client_id')::text as client_id,
    (payload->>'technician_id')::text as technician_id,
    (payload->>'type_id')::text as type_id,
    upper(trim((payload->>'priority')::text)) as priority,
    initcap(trim((payload->>'status')::text)) as status,
    (payload->>'created_at')::timestamptz as created_at,
    (payload->>'assigned_at')::timestamptz as assigned_at,
    (payload->>'started_at')::timestamptz as started_at,
    (payload->>'resolved_at')::timestamptz as resolved_at,
    (payload->>'closed_at')::timestamptz as closed_at
from {{ ref('current_records') }}
where entity='tickets'
