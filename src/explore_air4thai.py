import truststore
truststore.inject_into_ssl()

import requests

URL = "https://air4thai.pcd.go.th/services/getNewAQI_JSON.php"

response = requests.get(URL, timeout=30)
print("Status code:", response.status_code)

data = response.json()
stations = data["stations"]
print("Number of stations:", len(stations))

first = stations[0]
print("ID_station:", first["stationID"])
print("Name_station:", first["nameTH"])
print("coordinates:", first["lat"], first["long"])
print("data_last_version:", first["AQILast"])