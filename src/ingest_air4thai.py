import truststore
truststore.inject_into_ssl()

import json
from datetime import datetime
from pathlib import Path

import requests

URL = "https://air4thai.pcd.go.th/services/getNewAQI_JSON.php"
BRONZE_DIR = Path("data/bronze/air4thai")


def fetch() -> dict:
    """เรียก API แล้วคืนค่าเป็น dict"""
    response = requests.get(URL, timeout=30)
    response.raise_for_status()  # ถ้า status ไม่ใช่ 2xx จะ error ทันที
    return response.json()


def save_raw(data: dict) -> Path:
    """บันทึก JSON ดิบ แยกโฟลเดอร์ตามวันและชั่วโมงที่ดึง"""
    now = datetime.now()
    folder = BRONZE_DIR / f"date={now:%Y-%m-%d}" / f"hour={now:%H}"
    folder.mkdir(parents=True, exist_ok=True)

    path = folder / f"air4thai_{now:%Y%m%d_%H%M%S}.json"
    path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    return path


if __name__ == "__main__":
    data = fetch()
    path = save_raw(data)
    print(f"Saved {len(data['stations'])} stations to {path}")