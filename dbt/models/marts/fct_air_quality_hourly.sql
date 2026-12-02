with air as (
    select * from {{ ref('stg_air4thai') }}
),

weather as (
    select * from {{ ref('stg_open_meteo') }}
),

with_freshness as (
    select
        *,
        max(measured_at) over (partition by station_id) as station_last_measured,
        max(measured_at) over ()                       as latest_measured_overall
    from air
)

select
    a.reading_id,
    a.station_id,
    a.measured_at,
    a.pm25,
    a.pm10,
    a.o3,
    a.co,
    a.no2,
    a.so2,
    a.aqi,
    w.temperature_c,
    w.humidity_pct,
    w.precipitation_mm,
    w.wind_speed_kmh,
    w.wind_direction_deg,
    date_diff('hour', a.station_last_measured, a.latest_measured_overall) > 3 as is_stale
from with_freshness a
left join weather w
    on  a.station_id  = w.station_id
    and a.measured_at = w.observed_hour