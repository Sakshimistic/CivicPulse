-- Resolution time by category. Mature cohort (opened before 2026-08-01) avoids right-censoring bias.
select category,
       count(*) as closed_valid,
       round((percentile_cont(0.5) within group (order by resolution_hours))::numeric, 1) as median_hours,
       round((percentile_cont(0.9) within group (order by resolution_hours))::numeric, 1) as p90_hours,
       round(avg(resolution_hours)::numeric, 1) as mean_hours
from {{ ref('stg_service_request') }}
where is_valid_resolution and in_report_window and opened_date < '2026-08-01'
group by category
having count(*) >= 100
