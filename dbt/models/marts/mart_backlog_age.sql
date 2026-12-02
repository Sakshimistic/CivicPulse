-- Open backlog by age bucket as of the load's snapshot time. All open cases.
with open_cases as (
    select s.case_id,
           extract(epoch from (l.snapshot_ts - s.opened_ts)) / 3600.0 as age_hours
    from {{ ref('stg_service_request') }} s
    cross join (select snapshot_ts from {{ source('warehouse', 'etl_load_log') }} order by load_id desc limit 1) l
    where s.case_status = 'OPEN'
)
select case when age_hours < 24 * 8   then '1: 0-7 days'
            when age_hours < 24 * 31  then '2: 8-30 days'
            when age_hours < 24 * 91  then '3: 31-90 days'
            when age_hours < 24 * 366 then '4: 91-365 days'
            else '5: over 365 days' end as age_bucket,
       count(*) as open_requests
from open_cases
group by 1
