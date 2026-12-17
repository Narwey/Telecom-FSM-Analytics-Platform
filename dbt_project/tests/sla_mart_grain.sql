with expected as (
    select tenant_key,created_date,region_key,type_key,priority,sla_state,
        count(*) as tickets,count(*) filter(where sla_state='Met') as met,
        count(*) filter(where status='Resolved') as eligible
    from {{ ref('fact_interventions') }} group by 1,2,3,4,5,6
)
select e.* from expected e full join {{ ref('mart_sla_monitoring') }} m
    using(tenant_key,created_date,region_key,type_key,priority,sla_state)
where (e.tickets,e.met,e.eligible) is distinct from (m.created_tickets,m.sla_met,m.sla_eligible)
