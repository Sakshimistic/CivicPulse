-- Window-cohort requests at day x district x department x category grain. Feeds the dashboard filters.
-- Only additive measures (counts) live here: medians and rates cannot be re-aggregated across filters.
-- district_label comes from the official boundary polygons; 'Unassigned' = outside all ten districts.
select opened_date,
       district_geo_label as district_label,
       department_name,
       category,
       count(*) as requests,
       count(*) filter (where case_status = 'OPEN') as open_requests
from {{ ref('stg_service_request') }}
where in_report_window
group by opened_date, district_geo_label, department_name, category
