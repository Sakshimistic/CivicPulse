-- Backlog buckets must add up to the number of OPEN requests.
select b.total, o.expected
from (select sum(open_requests) as total from {{ ref('mart_backlog_age') }}) b
cross join (select count(*) as expected from {{ ref('stg_service_request') }} where case_status = 'OPEN') o
where b.total <> o.expected
