import truststore
truststore.inject_into_ssl()

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry


def make_session() -> requests.Session:
    """สร้าง session ที่ลองใหม่เองเมื่อ API ตอบ error ชั่วคราว"""
    retry = Retry(
        total=3,                                      # ลองใหม่สูงสุด 3 ครั้ง
        backoff_factor=2,                             # รอนานขึ้นทุกครั้ง: 2, 4, 8 วินาที
        status_forcelist=[429, 500, 502, 503, 504],   # status ที่ควรลองใหม่
        allowed_methods=["GET"],
    )
    adapter = HTTPAdapter(max_retries=retry)

    session = requests.Session()
    session.mount("http://", adapter)
    session.mount("https://", adapter)
    return session