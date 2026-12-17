select distinct on (entity,tenant_id,source_id) *
from {{ source('landing','records') }}
order by entity,tenant_id,source_id,change_id desc
