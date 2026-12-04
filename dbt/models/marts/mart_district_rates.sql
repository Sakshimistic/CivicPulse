-- Requests per 1,000 residents by council district (window cohort, about one year of data).
-- Population is an area-apportioned ACS estimate, so rates are approximate. Districts only (no Unassigned).
-- A higher rate means more requests were made, not necessarily more need: reporting habits differ by area.
select cg.district_label,
       v.requests,
       v.open_requests,
       p.population,
       round(1000.0 * v.requests / p.population, 1) as requests_per_1000,
       round(1000.0 * v.open_requests / p.population, 2) as open_per_1000,
       p.renter_share_pct,
       p.approx_median_household_income
from {{ ref('mart_district_volume') }} v
join {{ source('warehouse', 'dim_council_district') }} cg on cg.district_label = v.district_label
join {{ source('warehouse', 'dim_district_demographics') }} p on p.district_key = cg.district_key
