-- The fact table must have exactly the row count recorded by the loader.
select f.n, l.fact_rows
from (select count(*) as n from {{ source('warehouse', 'fact_service_request') }}) f
cross join (select fact_rows from {{ source('warehouse', 'etl_load_log') }} order by load_id desc limit 1) l
where f.n <> l.fact_rows
