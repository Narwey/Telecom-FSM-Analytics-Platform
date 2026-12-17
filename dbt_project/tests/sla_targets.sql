select * from {{ ref('stg_sla_rules') }} where hours is null or hours<=0
