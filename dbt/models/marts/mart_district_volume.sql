-- Volume by council district. Unassigned = source district 0, not a real district. Counts are not per-capita rates.
select district_label,
       count(*) as requests,
       count(*) filter (where case_status = 'OPEN') as open_requests
from {{ ref('stg_service_request') }}
where in_report_window
group by district_label
