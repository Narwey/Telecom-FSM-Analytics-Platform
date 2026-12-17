select d::date as date_key, extract(year from d)::int as year,
    date_trunc('month',d)::date as month_start,extract(isodow from d)::int as weekday
from (select (min(created_at) at time zone 'UTC')::date as start_date,
             (max(greatest(updated_at,resolved_at,closed_at)) at time zone 'UTC')::date as end_date
      from {{ ref('stg_tickets') }}) bounds
cross join lateral generate_series(start_date::timestamp,end_date::timestamp,interval '1 day') d
