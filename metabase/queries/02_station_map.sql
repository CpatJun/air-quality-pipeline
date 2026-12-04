-- Card: map of stations coloured by PM2.5 level (Visualization: Map → Pin map)
-- PM2.5 bands follow Thailand's Pollution Control Department (µg/m³, 24-h basis)
with latest as (
    select *
    from main.fct_air_quality_hourly
    where not is_stale
    qualify row_number() over (partition by station_id order by measured_at desc) = 1
)

select
    d.station_name_en,
    d.area_en,
    d.latitude,
    d.longitude,
    l.pm25,
    case
        when l.pm25 is null  then 'No data'
        when l.pm25 <= 15    then '1 Very good'
        when l.pm25 <= 25    then '2 Good'
        when l.pm25 <= 37.5  then '3 Moderate'
        when l.pm25 <= 75    then '4 Starting to affect health'
        else                      '5 Affects health'
    end as pm25_level,
    l.measured_at
from latest l
join main.dim_station d using (station_id)
