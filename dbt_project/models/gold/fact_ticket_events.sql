select e.tenant_id || '/' || e.id as event_key,f.ticket_key,f.tenant_key,f.client_key,f.region_key,f.type_key,
    e.tenant_id,e.ticket_id,e.sequence,e.status,e.event_at,(e.event_at at time zone 'UTC')::date as event_date
from {{ ref('event_checks') }} e join {{ ref('fact_interventions') }} f using(tenant_id,ticket_id)
