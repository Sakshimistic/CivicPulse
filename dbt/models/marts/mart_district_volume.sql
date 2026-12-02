-- Volume by council district using the official boundary polygons (district_geo_label).
-- Source-recorded district is kept alongside to show how many requests the polygons recover.
-- Counts are not per-capita rates. 'Unassigned' = outside all ten districts.
select district_geo_label as district_label,
       count(*) as requests,
       count(*) filter (where case_status = 'OPEN') as open_requests,
       count(*) filter (where district_label = 'Unassigned') as source_unassigned_requests
from {{ ref('stg_service_request') }}
where in_report_window
group by district_geo_label
