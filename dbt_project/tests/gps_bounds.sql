select * from {{ ref('mart_field_operations_map') }} where latitude not between -90 and 90 or longitude not between -180 and 180 or valid_location<>(latitude is not null and longitude is not null)
