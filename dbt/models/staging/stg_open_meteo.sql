with source as (
    select stationID, response, filename
    from {{ source('bronze', 'open_meteo') }}
),

flattened as (
    select
        stationID                                         as station_id,
        cast(response.current.time as timestamp)          as observed_at,
        date_trunc('hour', cast(response.current.time as timestamp)) as observed_hour,
        response.current.temperature_2m                   as temperature_c,
        response.current.relative_humidity_2m             as humidity_pct,
        response.current.precipitation                    as precipitation_mm,
        response.current.wind_speed_10m                   as wind_speed_kmh,
        response.current.wind_direction_10m               as wind_direction_deg,
        filename                                          as source_file
    from source
)

select
    station_id || '_' || strftime(observed_hour, '%Y%m%d%H') as weather_id,
    *
from flattened
qualify row_number() over (
    partition by station_id, observed_hour
    order by source_file desc
) = 1