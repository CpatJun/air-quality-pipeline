-- Card: stations whose latest reading is older than 3 hours (Visualization: Table)
with station_latest as (
    select station_id, max(measured_at) as last_measured_at
    from main.fct_air_quality_hourly
    group by station_id
),

overall as (
    select max(measured_at) as newest_reading
    from main.fct_air_quality_hourly
)

select
    s.station_id,
    d.station_name_th,
    d.area_th,
    s.last_measured_at,
    date_diff('hour', s.last_measured_at, o.newest_reading) as hours_behind
from station_latest s
cross join overall o
join main.dim_station d using (station_id)
where date_diff('hour', s.last_measured_at, o.newest_reading) > 3
order by hours_behind desc
