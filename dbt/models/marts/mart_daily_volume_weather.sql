-- Requests opened per day (window cohort) next to that day's weather. Weather is one airport station.
select d.opened_date,
       w.is_rain_day, w.precip_in, w.temp_max_f, w.temp_min_f, w.temp_mean_f, w.wind_avg_mph,
       d.requests, d.requests_property_maintenance, d.requests_solid_waste
from (
    select opened_date,
           count(*) as requests,
           count(*) filter (where category = 'Property Maintenance') as requests_property_maintenance,
           count(*) filter (where category = 'Solid Waste Services') as requests_solid_waste
    from {{ ref('stg_service_request') }}
    where in_report_window and opened_date between '2025-12-01' and '2026-10-31'
    group by opened_date
) d
join {{ source('warehouse', 'dim_weather_daily') }} w on w.date_key = to_char(d.opened_date, 'YYYYMMDD')::int
