select * from {{ ref('fact_interventions') }} where resolved_at<created_at or resolved_at>observed_at
