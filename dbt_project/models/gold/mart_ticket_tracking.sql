select f.*,1 as created_tickets,(status='Resolved')::int as resolved_tickets,
    (status in ('Open','In Progress','Reopened'))::int as backlog,
    (sla_state='Met')::int as sla_met,(sla_state in ('Met','Breached'))::int as sla_eligible,
    (reopen_count>0)::int as ever_reopened,(first_resolution is not null)::int as ever_resolved,
    coalesce(mature_first_resolution,0) as fix_eligible,coalesce(first_time_fix,0) as fixes,
    coalesce(resolution_hours,0) as resolution_hours_sum from {{ ref('fact_interventions') }} f
