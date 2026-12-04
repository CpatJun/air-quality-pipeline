import json

import pytest
import requests

import ingest_open_meteo as om


# ---------- session ปลอม แทนการเรียก API จริง ----------

class FakeResponse:
    def __init__(self, payload, status_ok=True):
        self._payload = payload
        self._status_ok = status_ok

    def raise_for_status(self):
        if not self._status_ok:
            raise requests.HTTPError("503 Service Unavailable")

    def json(self):
        return self._payload


class FakeSession:

    def __init__(self, status_ok=True):
        self.calls = []
        self.status_ok = status_ok

    def get(self, url, params=None, timeout=None):
        self.calls.append(params)
        lats = params["latitude"].split(",")
        payload = [{"latitude": float(lat)} for lat in lats]
        if len(payload) == 1:       # API จริงคืน dict เมื่อมีพิกัดเดียว
            payload = payload[0]
        return FakeResponse(payload, self.status_ok)


def make_stations(n):
    return [{"stationID": f"s{i}", "lat": str(i), "long": "100.0"} for i in range(n)]


# ---------- test ----------

def test_fetch_weather_splits_into_batches():
    session = FakeSession()

    om.fetch_weather(session, make_stations(120))

    # 120 สถานี แบ่งทีละ 50 → ต้องเรียก 3 ครั้ง (50 + 50 + 20)
    assert len(session.calls) == 3


def test_fetch_weather_pairs_station_id_with_response():
    stations = make_stations(120)

    results = om.fetch_weather(FakeSession(), stations)

    assert len(results) == 120
    for station, result in zip(stations, results):
        assert result["stationID"] == station["stationID"]
        assert result["response"]["latitude"] == float(station["lat"])


def test_fetch_weather_handles_single_location():
    results = om.fetch_weather(FakeSession(), make_stations(1))

    assert len(results) == 1
    assert results[0]["stationID"] == "s0"


def test_fetch_weather_raises_on_http_error():
    with pytest.raises(requests.HTTPError):
        om.fetch_weather(FakeSession(status_ok=False), make_stations(3))


def test_latest_air4thai_file_picks_newest(tmp_path, monkeypatch):
    monkeypatch.setattr(om, "AIR4THAI_DIR", tmp_path)
    old = tmp_path / "date=2026-11-30" / "hour=15" / "air4thai_20261130_150000.json"
    new = tmp_path / "date=2026-12-02" / "hour=16" / "air4thai_20261202_160000.json"
    for f in (old, new):
        f.parent.mkdir(parents=True)
        f.write_text("{}", encoding="utf-8")

    assert om.latest_air4thai_file() == new


def test_latest_air4thai_file_raises_when_empty(tmp_path, monkeypatch):
    monkeypatch.setattr(om, "AIR4THAI_DIR", tmp_path)

    with pytest.raises(FileNotFoundError):
        om.latest_air4thai_file()


def test_load_stations_keeps_only_needed_fields(tmp_path):
    path = tmp_path / "air4thai.json"
    path.write_text(json.dumps({"stations": [
        {"stationID": "02t", "lat": "13.7", "long": "100.5", "nameTH": "ทดสอบ"},
    ]}), encoding="utf-8")

    assert om.load_stations(path) == [{"stationID": "02t", "lat": "13.7", "long": "100.5"}]