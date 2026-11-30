from pathlib import Path

import duckdb

WAREHOUSE = Path("warehouse/air_quality.duckdb")
AIR4THAI_GLOB = "data/bronze/air4thai/**/*.json"

POLLUTANTS = ["PM25", "PM10", "O3", "CO", "NO2", "SO2"]


def build(con: duckdb.DuckDBPyConnection) -> None:
    # macro = ฟังก์ชัน SQL ที่สร้างเอง ใช้ซ้ำได้หลายคอลัมน์
    # แปลงข้อความเป็นตัวเลข และค่าติดลบ (-1, -999) ให้เป็น NULL
    con.sql("""
        CREATE OR REPLACE MACRO clean_num(x) AS
            CASE WHEN TRY_CAST(x AS DOUBLE) < 0 THEN NULL
                 ELSE TRY_CAST(x AS DOUBLE) END
    """)

    # สร้างคอลัมน์ของทุกมลพิษด้วย Python แทนการพิมพ์ซ้ำ 6 รอบ
    pollutant_cols = ",\n            ".join(
        f"clean_num(s.AQILast.{p}.value) AS {p.lower()}" for p in POLLUTANTS
    )

    con.sql("CREATE SCHEMA IF NOT EXISTS silver")
    con.sql(f"""
        CREATE OR REPLACE TABLE silver.air_quality AS
        SELECT
            s.stationID                            AS station_id,
            s.AQILast.date + s.AQILast.time        AS measured_at,
            {pollutant_cols},
            clean_num(s.AQILast.AQI.aqi)           AS aqi,
            filename                               AS source_file
        FROM (
            SELECT unnest(stations) AS s, filename
            FROM read_json_auto('{AIR4THAI_GLOB}', filename = true)
        )
        -- ลบข้อมูลซ้ำ: 1 แถวต่อ (สถานี, เวลาที่วัด) เลือกจากไฟล์ล่าสุด
        QUALIFY ROW_NUMBER() OVER (
            PARTITION BY station_id, measured_at
            ORDER BY source_file DESC
        ) = 1
    """)


def report(con: duckdb.DuckDBPyConnection) -> None:
    con.sql("""
        SELECT
            count(*)                                  AS rows,
            count(DISTINCT station_id)                AS stations,
            count(*) FILTER (WHERE pm25 IS NULL)      AS pm25_missing,
            round(avg(pm25), 1)                       AS pm25_avg,
            min(measured_at)                          AS first_measured,
            max(measured_at)                          AS last_measured
        FROM silver.air_quality
    """).show()


if __name__ == "__main__":
    WAREHOUSE.parent.mkdir(exist_ok=True)
    with duckdb.connect(str(WAREHOUSE)) as con:
        build(con)
        report(con)
    print(f"Silver table saved to {WAREHOUSE}")