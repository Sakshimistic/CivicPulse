-- One row per date x district x department x category. Returns rows only on duplicates.
select opened_date, district_label, department_name, category, count(*) as n
from {{ ref('mart_volume_cube') }}
group by 1, 2, 3, 4
having count(*) > 1
