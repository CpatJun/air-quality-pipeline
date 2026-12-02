select *
from {{ ref('stg_open_meteo') }}
where humidity_pct < 0 or humidity_pct > 100