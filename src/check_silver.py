import duckdb

with duckdb.connect("warehouse/air_quality.duckdb", read_only=True) as con:
    # 1) สรุปภาพรวม แสดงทุกคอลัมน์
    con.sql("""
        SELECT
            count(*)                              AS rows,
            count(DISTINCT station_id)            AS stations,
            count(*) FILTER (WHERE pm25 IS NULL)  AS pm25_missing,
            round(avg(pm25), 1)                   AS pm25_avg
        FROM silver.air_quality
    """).show(max_width=200)

    # 2) สถานีที่ไม่อัปเดตเกิน 3 ชั่วโมง
    con.sql("""
        SELECT
            station_id,
            max(measured_at)                                      AS last_measured,
            date_diff('hour', max(measured_at), now()::TIMESTAMP) AS hours_stale
        FROM silver.air_quality
        GROUP BY station_id
        HAVING hours_stale > 3
        ORDER BY hours_stale DESC
    """).show(max_width=200)