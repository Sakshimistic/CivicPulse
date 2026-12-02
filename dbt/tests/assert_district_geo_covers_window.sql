-- District volumes (by polygon) must add up to every request in the window cohort.
select s.total, w.expected
from (select sum(requests) as total from {{ ref('mart_district_volume') }}) s
cross join (select count(*) as expected from {{ ref('stg_service_request') }} where in_report_window) w
where s.total <> w.expected
