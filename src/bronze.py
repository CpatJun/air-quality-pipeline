import json
from datetime import datetime
from pathlib import Path

BRONZE_ROOT = Path("data/bronze")


def save_raw(source: str, data) -> Path:
    """บันทึก JSON ดิบ แยกโฟลเดอร์ตามแหล่งข้อมูล วัน และชั่วโมง"""
    now = datetime.now()
    folder = BRONZE_ROOT / source / f"date={now:%Y-%m-%d}" / f"hour={now:%H}"
    folder.mkdir(parents=True, exist_ok=True)

    path = folder / f"{source}_{now:%Y%m%d_%H%M%S}.json"
    path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    return path