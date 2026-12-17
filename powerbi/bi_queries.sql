-- Each statement is a separate Desktop import. Use the unqualified table name as its query name.
select * from gold.dim_date;
select * from gold.dim_clients;
select * from gold.dim_technicians;
select * from gold.dim_regions;
select * from gold.dim_tenants;
select * from gold.dim_intervention_types;
select * from gold.mart_ticket_tracking;
select event_key,ticket_key,tenant_key,client_key,region_key,type_key,tenant_id,ticket_id,
       sequence,status,event_at at time zone 'UTC' as event_at,event_date from gold.fact_ticket_events;

-- Independent analyst extracts
select * from gold.mart_technician_performance;
select * from gold.mart_sla_monitoring;
select * from gold.mart_field_operations_map;

-- Compare the Desktop cards with all slicers cleared or apply the same WHERE filters.
select count(*) as created,sum(resolved_tickets) as resolved,sum(backlog) as backlog,
       sum(sla_met)::numeric/nullif(sum(sla_eligible),0) as compliance,
       sum(fixes)::numeric/nullif(sum(fix_eligible),0) as first_time_fix,
       sum(ever_reopened)::numeric/nullif(sum(ever_resolved),0) as reopening_rate,
       sum(resolution_hours_sum)/nullif(sum(resolved_tickets),0) as mttr_hours
from gold.mart_ticket_tracking;
select date_trunc('month',resolved_date)::date as month,count(*) as monthly_resolved
from gold.fact_interventions where status='Resolved' group by 1 order by 1;
select region_key,city,count(*) as tickets,count(*) filter(where valid_location) as mappable,
       sum(sla_met)::numeric/nullif(sum(sla_eligible),0) as regional_compliance,
       sum(backlog) filter(where technician_key not like '%/~unassigned') as workload
from gold.mart_field_operations_map group by 1,2 order by 1,2;
