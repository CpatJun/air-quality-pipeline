-- test จะ fail ถ้า query นี้คืนแถวใดก็ตามออกมา
select *
from {{ ref('stg_air4thai') }}
where pm25 > 1000