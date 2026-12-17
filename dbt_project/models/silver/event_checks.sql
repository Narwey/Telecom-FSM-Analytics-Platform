with ordered as (
    select *, lag(status) over w as prior_status, lag(event_at) over w as prior_time,
        row_number() over w as expected_sequence
    from {{ ref('stg_events') }}
    window w as (partition by tenant_id,ticket_id order by sequence,id)
)
select *, coalesce(sequence=expected_sequence and event_at is not null and
    case when sequence=1 then status='Open'
         when event_at<prior_time then false
         when prior_status='Open' then status in ('In Progress','Cancelled')
         when prior_status='In Progress' then status in ('Resolved','Cancelled')
         when prior_status='Resolved' then status='Reopened'
         when prior_status='Reopened' then status in ('In Progress','Resolved','Cancelled')
         else false end,false) as valid_transition
from ordered
