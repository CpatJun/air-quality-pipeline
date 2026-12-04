with source as (
    select unnest(stations) as s, filename
    from {{ source('bronze', 'air4thai') }}
)

select
    s.stationID                   as station_id,
    s.nameTH                      as station_name_th,
    s.nameEN                      as station_name_en,
    s.areaTH                      as area_th,
    s.areaEN                      as area_en,
    s.stationType                 as station_type,
    try_cast(s.lat as double)     as latitude,
    try_cast(s.long as double)    as longitude
from source
-- เก็บข้อมูลล่าสุดของแต่ละสถานี (ถ้าสถานีเปลี่ยนชื่อหรือย้ายที่ จะได้ค่าใหม่)
qualify row_number() over (
    partition by station_id
    order by filename desc
) = 1