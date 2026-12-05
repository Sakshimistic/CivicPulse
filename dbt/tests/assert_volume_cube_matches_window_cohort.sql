-- The cube must add up to every window-cohort request and every open one. Returns rows only on mismatch.
select c.requests, c.open_requests, s.requests as expected_requests, s.open_requests as expected_open
from (select sum(requests) as requests, sum(open_requests) as open_requests from {{ ref('mart_volume_cube') }}) c
cross join (select count(*) as requests, count(*) filter (where case_status = 'OPEN') as open_requests
            from {{ ref('stg_service_request') }} where in_report_window) s
where c.requests <> s.requests or c.open_requests <> s.open_requests
