select tenant_key,created_date,region_key,type_key,priority,sla_state,
    sum(created_tickets) as created_tickets,
    sum(sla_met) as sla_met,
    sum(sla_eligible) as sla_eligible
from {{ ref('mart_ticket_tracking') }}
group by tenant_key,created_date,region_key,type_key,priority,sla_state
