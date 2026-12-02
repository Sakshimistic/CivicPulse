-- One row per request with dimensions joined in. No filtering: marts apply the window cohort explicitly.
select
    f.case_id,
    d.full_date            as opened_date,
    d.year_month           as opened_year_month,
    d.weekday_name         as opened_weekday,
    f.opened_hour,
    f.opened_ts,
    f.closed_ts,
    f.case_status,
    f.is_late_source,
    f.resolution_hours,
    f.is_valid_resolution,
    f.in_report_window,
    dep.department_name,
    it.category,
    it.reason_name,
    it.type_name,
    cd.district_label,                      -- as recorded in the source (0 = Unassigned)
    cg.district_label as district_geo_label, -- from official boundary polygons
    sc.channel_label,
    f.latitude,
    f.longitude
from {{ source('warehouse', 'fact_service_request') }} f
join {{ source('warehouse', 'dim_date') }} d              on d.date_key = f.opened_date_key
join {{ source('warehouse', 'dim_department') }} dep      on dep.department_key = f.department_key
join {{ source('warehouse', 'dim_issue_type') }} it       on it.issue_type_key = f.issue_type_key
join {{ source('warehouse', 'dim_council_district') }} cd on cd.district_key = f.district_key
join {{ source('warehouse', 'dim_council_district') }} cg on cg.district_key = f.district_geo_key
join {{ source('warehouse', 'dim_source_channel') }} sc    on sc.channel_key = f.channel_key
