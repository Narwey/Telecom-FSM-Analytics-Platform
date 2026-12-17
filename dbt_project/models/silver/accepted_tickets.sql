select * from {{ ref('ticket_checks') }} where rejection is null
