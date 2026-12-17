{{ config(schema='audit') }}
select tenant_id,ticket_id,id as source_id,change_id,rejection from {{ ref('ticket_checks') }} where rejection is not null
