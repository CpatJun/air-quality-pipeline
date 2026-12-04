-- Card: 10 stations with the highest PM2.5 right now (Visualization: Row chart)
with latest as (
    select *
    from main.fct_air_quality_hourly
    where not is_stale and pm25 is not null
    qualify row_number() over (partition by station_id order by measured_at desc) = 1
)

select
    d.station_name_en || ' (' || l.station_id || ')' as station,
    l.pm25
from latest l
join main.dim_station d using (station_id)
order by l.pm25 desc
limit 10
