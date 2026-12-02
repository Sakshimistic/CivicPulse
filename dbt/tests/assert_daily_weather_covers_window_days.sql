-- Every day from 2025-12-01 to 2026-10-31 (335 days) must have weather and volume.
select count(*) as days from {{ ref('mart_daily_volume_weather') }} having count(*) <> 335
