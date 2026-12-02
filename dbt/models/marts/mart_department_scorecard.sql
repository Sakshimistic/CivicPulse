-- Volume, open share and median resolution by department (window cohort). Descriptive, not a performance ranking.
select department_name,
       count(*) as requests,
       count(*) filter (where case_status = 'OPEN') as open_requests,
       round(100.0 * count(*) filter (where case_status = 'OPEN') / count(*), 1) as open_pct,
       round((percentile_cont(0.5) within group (order by resolution_hours))::numeric, 1) as median_resolution_hours
from {{ ref('stg_service_request') }}
where in_report_window
group by department_name
