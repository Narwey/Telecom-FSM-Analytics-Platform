select tenant_id || '/' || id as client_key, tenant_id,id,name, region_id,city,
  case when latitude between -90 and 90 and longitude between -180 and 180 then latitude end as latitude,
  case when latitude between -90 and 90 and longitude between -180 and 180 then longitude end as longitude
from {{ ref('stg_clients') }}
