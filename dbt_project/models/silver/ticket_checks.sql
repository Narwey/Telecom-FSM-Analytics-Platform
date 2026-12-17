with ranked as (
    select *, row_number() over(partition by tenant_id,ticket_id order by updated_at desc,change_id desc,id) as version_rank
    from {{ ref('stg_tickets') }}
)
select t.*, c.region_id,c.city,s.hours as target_hours,
    t.created_at + s.hours*interval '1 hour' as deadline,
    case when t.resolved_at>=t.created_at and t.status='Resolved'
         then extract(epoch from (t.resolved_at-t.created_at))/3600 end as resolution_hours,
    case when t.technician_id is null then '~unassigned' when tech.id is null then '~unknown'
         else tech.id end as responsible_id,
    c.latitude between -90 and 90 and c.longitude between -180 and 180 as valid_location,
    lc.reopen_count, lc.first_resolution,lc.early_reopens,
    case when version_rank>1 then 'duplicate_business_key'
         when c.id is null or typ.id is null or reg.id is null then 'missing_reference'
         when s.hours is null or s.hours<=0 then 'invalid_priority'
         when t.created_at is null or t.assigned_at<t.created_at or t.started_at<t.assigned_at
           or t.started_at<t.created_at or t.resolved_at<=t.created_at or t.resolved_at<t.started_at
           or t.closed_at<t.resolved_at then 'invalid_time_order'
         when t.status not in ('Open','In Progress','Resolved','Reopened','Cancelled')
           or (t.status='Resolved') is distinct from (t.resolved_at is not null)
           or (t.closed_at is not null and t.resolved_at is null)
           or (t.status in ('In Progress','Reopened','Resolved') and (t.started_at is null or t.assigned_at is null))
           then 'invalid_lifecycle'
         when lc.valid_events is distinct from true or lc.first_event<>t.created_at
           or lc.last_status is distinct from t.status
           or (t.status='Resolved' and lc.latest_resolution is distinct from t.resolved_at)
           then 'invalid_event_history' end as rejection,
    t.status='Resolved' and t.closed_at is null as missing_closure
from ranked t
left join {{ ref('stg_clients') }} c on (c.tenant_id,c.id)=(t.tenant_id,t.client_id)
left join {{ ref('stg_regions') }} reg on (reg.tenant_id,reg.id)=(c.tenant_id,c.region_id)
left join {{ ref('stg_intervention_types') }} typ on (typ.tenant_id,typ.id)=(t.tenant_id,t.type_id)
left join {{ ref('stg_technicians') }} tech on (tech.tenant_id,tech.id)=(t.tenant_id,t.technician_id)
left join {{ ref('stg_sla_rules') }} s on (s.tenant_id,s.id)=(t.tenant_id,t.priority)
left join {{ ref('lifecycle') }} lc on (lc.tenant_id,lc.ticket_id)=(t.tenant_id,t.ticket_id)
