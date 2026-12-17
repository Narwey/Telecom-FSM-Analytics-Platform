select tenant_id,ticket_id from {{ ref('fact_interventions') }} group by 1,2 having count(*)<>1
