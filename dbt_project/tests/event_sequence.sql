select e.* from {{ ref('fact_ticket_events') }} e join {{ ref('event_checks') }} v on (v.tenant_id,v.ticket_id,v.sequence)=(e.tenant_id,e.ticket_id,e.sequence) where not v.valid_transition
