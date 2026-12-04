from datetime import datetime, timedelta

from airflow.providers.standard.operators.bash import BashOperator
from airflow.sdk import DAG

PROJECT = "/opt/project"
VENV = "/home/airflow/project-venv/bin"

default_args = {
    "retries": 2,                          # ถ้า fail ลองใหม่อีก 2 ครั้ง
    "retry_delay": timedelta(minutes=5),   # รอ 5 นาทีก่อนลองใหม่
}

with DAG(
    dag_id="air_quality_hourly",
    schedule="15 * * * *",                 # ทุกชั่วโมง ที่นาทีที่ 15
    start_date=datetime(2026, 12, 1),
    catchup=False,                         # ไม่ต้องรันย้อนหลังตั้งแต่ start_date
    max_active_runs=1,                     # รันได้ทีละรอบ กัน DuckDB ถูกเขียนพร้อมกัน
    default_args=default_args,
    tags=["air_quality"],
) as dag:

    ingest_air4thai = BashOperator(
        task_id="ingest_air4thai",
        bash_command=f"cd {PROJECT} && {VENV}/python src/ingest_air4thai.py",
    )

    ingest_open_meteo = BashOperator(
        task_id="ingest_open_meteo",
        bash_command=f"cd {PROJECT} && {VENV}/python src/ingest_open_meteo.py",
    )

    dbt_build = BashOperator(
        task_id="dbt_build",
        bash_command=f"cd {PROJECT}/dbt && {VENV}/dbt build --no-partial-parse",
    )

    ingest_air4thai >> ingest_open_meteo >> dbt_build