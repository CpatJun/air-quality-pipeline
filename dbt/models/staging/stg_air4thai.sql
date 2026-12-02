{% set pollutants = ['PM25', 'PM10', 'O3', 'CO', 'NO2', 'SO2'] %}

with source as (
    select unnest(stations) as s, filename
    from {{ source('bronze', 'air4thai') }}
),

flattened as (
    select
        s.stationID                         as station_id,
        s.AQILast.date + s.AQILast.time     as measured_at,
        {% for p in pollutants %}
        {{ clean_num('s.AQILast.' ~ p ~ '.value') }} as {{ p | lower }},
        {% endfor %}
        {{ clean_num('s.AQILast.AQI.aqi') }} as aqi,
        filename                            as source_file
    from source
)

select
    station_id || '_' || strftime(measured_at, '%Y%m%d%H') as reading_id,
    *
from flattened
qualify row_number() over (
    partition by station_id, measured_at
    order by source_file desc
) = 1