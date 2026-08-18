import json
import random
import time
from pathlib import Path
import requests
from datetime import datetime, timezone
from app.config import settings

BASELINES_PATH = Path(__file__).parent / "region_baselines.json"
HEADERS = {"X-API-Key": settings.ingestion_api_key}

with open(BASELINES_PATH) as f:
    region_baselines = json.load(f)

devices = []
device_region = {}
device_station = {}
baseline = {}
device_coords = {}

for region, data in region_baselines.items():
    for station in data["stations"]:
        device_code = f"DWLR-{station['station_name'][:12].upper().replace(' ', '_')}"
        devices.append(device_code)
        device_region[device_code] = region
        device_station[device_code] = station["station_name"]
        baseline[device_code] = station["avg_level"]
        device_coords[device_code] = (station["latitude"], station["longitude"])

battery = {d: 100.0 for d in devices}
flatline_counter = {d: 0 for d in devices}

def register_devices():
    for device_code in devices:
        lat, lon = device_coords[device_code]
        payload = {
            "device_code": device_code,
            "region": device_region[device_code],
            "latitude": lat,
            "longitude": lon,
        }
        try:
            requests.post(f"{settings.api_base_url}/devices", json=payload, headers=HEADERS, timeout=5)
        except requests.RequestException as e:
            print(f"Failed to register {device_code}: {e}")

def next_reading(device_code: str):
    if flatline_counter[device_code] > 0:
        flatline_counter[device_code] -= 1
        water_level = baseline[device_code]
    else:
        water_level = baseline[device_code] + random.gauss(0, max(baseline[device_code] * 0.05, 0.3))
    battery[device_code] = max(0, battery[device_code] - random.uniform(0.1, 0.3))
    roll = random.random()
    if roll < 0.02:
        water_level = random.uniform(80, 120)
    elif roll < 0.04:
        battery[device_code] = random.uniform(1, 15)
    elif roll < 0.06:
        return None
    elif roll < 0.08:
        flatline_counter[device_code] = 6
    return {
        "device_code": device_code,
        "water_level": round(max(water_level, 0), 2),
        "battery_level": round(battery[device_code], 2),
        "recorded_at": datetime.now(timezone.utc).isoformat(),
    }

def run(cycles: int = 100, delay_seconds: float = 2.0):
    print(f"Simulating {len(devices)} devices seeded from real CGWB station baselines")
    register_devices()
    for _ in range(cycles):
        for device_code in devices:
            payload = next_reading(device_code)
            if payload is None:
                continue
            try:
                requests.post(f"{settings.api_base_url}/ingestion/readings", json=payload, headers=HEADERS, timeout=5)
            except requests.RequestException as e:
                print(f"Failed to post reading for {device_code}: {e}")
        time.sleep(delay_seconds)

if __name__ == "__main__":
    run()
