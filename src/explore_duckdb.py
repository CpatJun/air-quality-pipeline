import duckdb

con = duckdb.connect()  # ฐานข้อมูลชั่วคราวในหน่วยความจำ ยังไม่สร้างไฟล์

# 1) นับว่ามีข้อมูลกี่แถว และมาจากกี่ไฟล์
con.sql("""
    SELECT count(*) AS rows, count(DISTINCT filename) AS files
    FROM (
        SELECT unnest(stations) AS s, filename
        FROM read_json_auto('data/bronze/air4thai/**/*.json', filename = true)
    )
""").show()

# 2) ดึงค่า PM2.5 ของแต่ละสถานีออกมาเป็นตาราง
con.sql("""
    SELECT
        s.stationID           AS station_id,
        s.nameTH              AS station_name,
        s.AQILast.date        AS date,
        s.AQILast.time        AS time,
        s.AQILast.PM25.value  AS pm25
    FROM (
        SELECT unnest(stations) AS s
        FROM read_json_auto('data/bronze/air4thai/**/*.json')
    )
    LIMIT 10
""").show()