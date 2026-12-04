FROM apache/airflow:3.3.2-python3.12

# เว็บ Air4Thai ไม่ได้ส่ง intermediate certificate มาครบ
# จึงติดตั้งใบที่ขาดจาก Let's Encrypt ไว้ล่วงหน้า (ตรวจแล้วว่าต่อสายถึง ISRG Root X1)
USER root
COPY certs/*.crt /usr/local/share/ca-certificates/
RUN update-ca-certificates
USER airflow

# สร้าง virtual environment แยกสำหรับโค้ดของโปรเจค
# เพื่อไม่ให้ library ของ dbt ไปชนกับ library ของ Airflow
COPY requirements.txt /tmp/requirements.txt
RUN python -m venv /home/airflow/project-venv \
 && /home/airflow/project-venv/bin/pip install --no-cache-dir -r /tmp/requirements.txt