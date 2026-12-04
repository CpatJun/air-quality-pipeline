import json

import bronze


def test_save_raw_writes_partitioned_file(tmp_path, monkeypatch):
    # ให้บันทึกลงโฟลเดอร์ชั่วคราว ไม่ใช่ data/ จริง
    monkeypatch.setattr(bronze, "BRONZE_ROOT", tmp_path)

    path = bronze.save_raw("air4thai", {"stations": []})

    # path ต้องเป็น <root>/air4thai/date=YYYY-MM-DD/hour=HH/air4thai_....json
    relative = path.relative_to(tmp_path).parts
    assert relative[0] == "air4thai"
    assert relative[1].startswith("date=")
    assert relative[2].startswith("hour=")
    assert path.name.startswith("air4thai_") and path.suffix == ".json"


def test_save_raw_keeps_thai_text(tmp_path, monkeypatch):
    monkeypatch.setattr(bronze, "BRONZE_ROOT", tmp_path)
    data = {"nameTH": "สวนสาธารณะธารา"}

    path = bronze.save_raw("air4thai", data)

    text = path.read_text(encoding="utf-8")
    assert "สวนสาธารณะธารา" in text          # เก็บเป็นตัวอักษรไทยจริง
    assert json.loads(text) == data          # อ่านกลับมาได้เหมือนเดิม