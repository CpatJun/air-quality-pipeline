-- Card: headline numbers (Number / Smart scalar cards)
-- Latest reading per station, then summarise
with latest as (
    select *
    from main.fct_air_quality_hourly
    qualify row_number() over (partition by station_id order by measured_at desc) = 1
)

select
    count(*)                                          as stations,
    round(avg(pm25) filter (where not is_stale), 1)   as avg_pm25_latest,
    count(*) filter (where is_stale)                  as stale_stations,
    max(measured_at)                                  as last_measured_at
from latest
