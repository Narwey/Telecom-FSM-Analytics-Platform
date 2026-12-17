select tenant_id || '/' || id as technician_key, tenant_id,id,name, region_id
from {{ ref('stg_technicians') }}
union all
select t.tenant_id || '/' || m.id,t.tenant_id,m.id,m.name,null::text
from {{ ref('stg_tenants') }} t cross join (values ('~unknown','Unknown technician'),('~unassigned','Unassigned')) m(id,name)
