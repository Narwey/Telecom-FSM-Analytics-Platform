with expected as (
    select tenant_key,created_date,technician_key,
        count(*) as tickets,count(*) filter(where status='Resolved') as resolved,
        count(*) filter(where status in ('Open','In Progress','Reopened')) as backlog,
        sum(coalesce(resolution_hours,0)) as hours,sum(coalesce(first_time_fix,0)) as fixes,
        sum(coalesce(mature_first_resolution,0)) as eligible
    from {{ ref('fact_interventions') }} group by 1,2,3
)
select e.* from expected e full join {{ ref('mart_technician_performance') }} m
    using(tenant_key,created_date,technician_key)
where (e.tickets,e.resolved,e.backlog,e.hours,e.fixes,e.eligible) is distinct from
      (m.created_tickets,m.resolved_tickets,m.backlog,m.resolution_hours_sum,m.fixes,m.fix_eligible)
