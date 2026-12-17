with events as (
    select *, min(event_at) filter(where status='Resolved') over(partition by tenant_id,ticket_id) as first_resolution
    from {{ ref('event_checks') }}
)
select tenant_id,ticket_id,bool_and(valid_transition) as valid_events,
    min(event_at) as first_event,max(event_at) as last_event,
    (array_agg(status order by sequence desc,id desc))[1] as last_status,
    min(first_resolution) as first_resolution,
    max(event_at) filter(where status='Resolved') as latest_resolution,
    count(*) filter(where status='Reopened') as reopen_count,
    count(*) filter(where status='Reopened' and event_at<=first_resolution+interval '7 days') as early_reopens
from events group by tenant_id,ticket_id
