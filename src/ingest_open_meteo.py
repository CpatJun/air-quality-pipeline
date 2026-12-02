import json
from pathlib import Path

import requests

from bronze import save_raw
from http_client import make_session

URL = "https://api.open-meteo.com/v1/forecast"
AIR4THAI_DIR = Path("data/bronze/air4thai")
CURRENT_VARS = "temperature_2m,relative_humidity_2m,precipitation,wind_speed_10m,wind_direction_10m"
BATCH_SIZE = 50  # ส่งพิกัดทีละ 50 สถานีต่อ 1 request


def latest_air4thai_file() -> Path:
    """หาไฟล์ Air4Thai ล่าสุด เพื่อเอาพิกัดของสถานี"""
    files = sorted(AIR4THAI_DIR.rglob("*.json"))
    if not files:
        raise FileNotFoundError("ยังไม่มีข้อมูล Air4Thai ให้รัน ingest_air4thai.py ก่อน")
    return files[-1]


def load_stations(path: Path) -> list[dict]:
    data = json.loads(path.read_text(encoding="utf-8"))
    return [
        {"stationID": s["stationID"], "lat": s["lat"], "long": s["long"]}
        for s in data["stations"]
    ]


def fetch_weather(session: requests.Session, stations: list[dict]) -> list[dict]:
    results = []
    for i in range(0, len(stations), BATCH_SIZE):
        batch = stations[i : i + BATCH_SIZE]
        params = {
            "latitude": ",".join(s["lat"] for s in batch),
            "longitude": ",".join(s["long"] for s in batch),
            "hourly": CURRENT_VARS,     # เดิมคือ "current"
            "past_hours": 6,            # ย้อนหลัง 6 ชั่วโมง
            "forecast_hours": 1,        # รวมชั่วโมงปัจจุบัน
            "timezone": "Asia/Bangkok",
        }
        response = session.get(URL, params=params, timeout=30)
        response.raise_for_status()

        body = response.json()
        if isinstance(body, dict):  # ถ้ามีพิกัดเดียว API จะคืน dict แทน list
            body = [body]

        # จับคู่ stationID กับผลลัพธ์ โดยไม่แก้ข้อมูลที่ API ส่งมา
        for station, weather in zip(batch, body):
            results.append({"stationID": station["stationID"], "response": weather})
    return results


if __name__ == "__main__":
    stations = load_stations(latest_air4thai_file())
    session = make_session()
    data = fetch_weather(session, stations)
    path = save_raw("open_meteo", data)
    print(f"Saved weather for {len(data)} stations to {path}")