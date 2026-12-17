select tenant_id || '/' || id as tenant_key, tenant_id,id,name
from {{ ref('stg_tenants') }}
