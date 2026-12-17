select tenant_id || '/' || id as type_key, tenant_id,id,name
from {{ ref('stg_intervention_types') }}
