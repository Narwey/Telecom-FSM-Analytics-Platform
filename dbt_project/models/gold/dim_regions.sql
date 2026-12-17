select tenant_id || '/' || id as region_key, tenant_id,id,name
from {{ ref('stg_regions') }}
