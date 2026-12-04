select count(*) as districts from {{ ref('mart_district_rates') }} having count(*) <> 10
