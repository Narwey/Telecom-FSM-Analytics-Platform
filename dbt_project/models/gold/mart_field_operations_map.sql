select f.ticket_key,f.tenant_key,f.region_key,f.technician_key,f.type_key,f.created_date,
    f.city,c.latitude,c.longitude,f.valid_location,f.priority,f.sla_state,f.sla_met,f.sla_eligible,f.backlog
from {{ ref('mart_ticket_tracking') }} f join {{ ref('dim_clients') }} c using(client_key)
