with source as (
    select stationID, response, filename
    from {{ source('bronze', 'open_meteo') }}
),

hourly as (
    -- hourly มาเป็น list คู่ขนานกัน เช่น time: [12:00, 13:00, ...] และ temperature: [30.1, 31.2, ...]
    -- DuckDB จะ unnest หลาย list ใน select เดียวกันแบบจับคู่ตามตำแหน่ง
    select
        stationID                                     as station_id,
        unnest(response.hourly.time)                  as observed_time,
        unnest(response.hourly.temperature_2m)        as temperature_c,
        unnest(response.hourly.relative_humidity_2m)  as humidity_pct,
        unnest(response.hourly.precipitation)         as precipitation_mm,
        unnest(response.hourly.wind_speed_10m)        as wind_speed_kmh,
        unnest(response.hourly.wind_direction_10m)    as wind_direction_deg,
        filename                                      as source_file
    from source
)

select
    station_id || '_' || strftime(cast(observed_time as timestamp), '%Y%m%d%H') as weather_id,
    station_id,
    cast(observed_time as timestamp) as observed_hour,
    temperature_c,
    humidity_pct,
    precipitation_mm,
    wind_speed_kmh,
    wind_direction_deg,
    source_file
from hourly
qualify row_number() over (
    partition by station_id, observed_hour
    order by source_file desc
) = 1