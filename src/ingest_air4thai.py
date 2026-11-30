import requests

from bronze import save_raw
from http_client import make_session

URL = "https://air4thai.pcd.go.th/services/getNewAQI_JSON.php"


def fetch(session: requests.Session) -> dict:
    response = session.get(URL, timeout=30)
    response.raise_for_status()
    return response.json()


if __name__ == "__main__":
    session = make_session()
    data = fetch(session)
    path = save_raw("air4thai", data)
    print(f"Saved {len(data['stations'])} stations to {path}")