with history as (
    select ticket_key,min(event_at) filter(where status='Resolved') as first_fix
    from {{ ref('fact_ticket_events') }} group by ticket_key
), observed as (
    select h.ticket_key,h.first_fix,count(e.event_key) as early_reopens
    from history h left join {{ ref('fact_ticket_events') }} e
      on e.ticket_key=h.ticket_key and e.status='Reopened'
      and e.event_at between h.first_fix and h.first_fix+interval '7 days'
    group by h.ticket_key,h.first_fix
)
select t.ticket_key from {{ ref('mart_ticket_tracking') }} t join observed h using(ticket_key)
where t.fix_eligible<>(case when t.observed_at>=h.first_fix+interval '7 days' then 1 else 0 end)
   or t.fixes<>(case when t.observed_at>=h.first_fix+interval '7 days' and early_reopens=0 then 1 else 0 end)
