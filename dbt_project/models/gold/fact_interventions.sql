with clock as (select max(updated_at) as observed_at from {{ ref('current_records') }})
select tenant_id || '/' || ticket_id as ticket_key, tenant_id,ticket_id,
    tenant_id || '/' || tenant_id as tenant_key,tenant_id || '/' || client_id as client_key,
    tenant_id || '/' || responsible_id as technician_key,tenant_id || '/' || region_id as region_key,
    tenant_id || '/' || type_id as type_key,city,status,priority,
    created_at,assigned_at,started_at,resolved_at,closed_at,updated_at,
    (created_at at time zone 'UTC')::date as created_date,(resolved_at at time zone 'UTC')::date as resolved_date,
    target_hours,deadline,resolution_hours,reopen_count,first_resolution,observed_at,
    coalesce(valid_location,false) as valid_location,missing_closure,
    case when status='Cancelled' then 'Excluded'
         when status='Resolved' then case when resolved_at<=deadline then 'Met' else 'Breached' end
         when observed_at>deadline then 'Open overdue' else 'Open within target' end as sla_state,
    (first_resolution+interval '7 days'<=observed_at)::int as mature_first_resolution,
    (first_resolution+interval '7 days'<=observed_at and early_reopens=0)::int as first_time_fix
from {{ ref('accepted_tickets') }} cross join clock
