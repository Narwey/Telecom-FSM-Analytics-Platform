select f.ticket_key from {{ ref('fact_interventions') }} f
join {{ ref('dim_technicians') }} technicians using(technician_key)
join {{ ref('dim_clients') }} clients using(client_key)
join {{ ref('dim_intervention_types') }} intervention_types using(type_key)
join {{ ref('dim_regions') }} regions using(region_key)
join {{ ref('dim_tenants') }} tenants using(tenant_key)
where technicians.tenant_id<>f.tenant_id or clients.tenant_id<>f.tenant_id or intervention_types.tenant_id<>f.tenant_id or regions.tenant_id<>f.tenant_id or tenants.tenant_id<>f.tenant_id
