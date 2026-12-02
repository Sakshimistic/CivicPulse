-- Requests per complete month with month-over-month change (window cohort).
with monthly as (
    select opened_year_month as year_month, count(*) as requests
    from {{ ref('stg_service_request') }}
    where in_report_window
      and opened_date between '2025-12-01' and '2026-10-31'   -- complete months only
    group by 1
)
select year_month, requests,
       round(100.0 * (requests - lag(requests) over (order by year_month))
             / lag(requests) over (order by year_month), 1) as mom_change_pct
from monthly
