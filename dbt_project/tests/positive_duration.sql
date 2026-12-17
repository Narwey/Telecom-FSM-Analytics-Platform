select * from {{ ref('fact_interventions') }} where resolution_hours<=0 or (status='Resolved')<>(resolution_hours is not null)
