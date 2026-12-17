select tenant_key,created_date,technician_key,
    sum(created_tickets) as created_tickets,
    sum(resolved_tickets) as resolved_tickets,
    sum(backlog) as backlog,
    sum(ever_reopened) as ever_reopened,
    sum(ever_resolved) as ever_resolved,
    sum(fixes) as fixes,
    sum(fix_eligible) as fix_eligible,
    sum(resolution_hours_sum) as resolution_hours_sum
from {{ ref('mart_ticket_tracking') }}
group by tenant_key,created_date,technician_key
