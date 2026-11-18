"""Download one zone-year of day-ahead GFS temperature.

Usage: py -3.13 fetch_temps.py CE 2024

temperature_2m_previous_day1 from Open-Meteo, models=gfs_seamless: the GFS
temperature predicted 24 hours before that hour. Times are America/New_York.
The city is a point inside the PJM zone, not a centroid. Weights are not
applied. Files in data/temps/ are not committed.
"""

import csv
import json
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent

ZONES = {
    "AE": ("Atlantic City", 39.3643, -74.4229),
    "AEP": ("Columbus", 39.9612, -82.9988),
    "AP": ("Charleston WV", 38.3498, -81.6326),
    "ATSI": ("Cleveland", 41.4993, -81.6944),
    "BC": ("Baltimore", 39.2904, -76.6122),
    "CE": ("Chicago", 41.8781, -87.6298),
    "DAY": ("Dayton", 39.7589, -84.1916),
    "DEOK": ("Cincinnati", 39.1031, -84.5120),
    "DOM": ("Richmond", 37.5407, -77.4360),
    "DPL": ("Wilmington DE", 39.7447, -75.5484),
    "DUQ": ("Pittsburgh", 40.4406, -79.9959),
    "EKPC": ("Lexington KY", 38.0406, -84.5037),
    "JC": ("New Brunswick", 40.4862, -74.4518),
    "ME": ("Reading PA", 40.3356, -75.9269),
    "PE": ("Philadelphia", 39.9526, -75.1652),
    "PEP": ("Washington DC", 38.9072, -77.0369),
    "PL": ("Allentown", 40.6023, -75.4714),
    "PN": ("Altoona", 40.5187, -78.3947),
    "PS": ("Newark", 40.7357, -74.1724),
    "RECO": ("Spring Valley NY", 41.1126, -74.0438),
}

RANGES = {
    "2022": ("2022-01-01", "2022-12-31"),
    "2023": ("2023-01-01", "2023-12-31"),
    "2024": ("2024-01-01", "2024-12-31"),
    "2025": ("2025-01-01", "2025-12-31"),
    "2026": ("2026-01-01", "2026-11-17"),
}

FIELDS = [
    "zone",
    "place",
    "latitude",
    "longitude",
    "time_local",
    "temp_f_previous_day",
]


def fetch(lat, lon, start, end):
    url = (
        "https://previous-runs-api.open-meteo.com/v1/forecast"
        f"?latitude={lat}&longitude={lon}"
        f"&start_date={start}&end_date={end}"
        "&hourly=temperature_2m_previous_day1"
        "&models=gfs_seamless"
        "&temperature_unit=fahrenheit"
        "&timezone=America%2FNew_York"
    )
    last_error = None
    for attempt in range(3):
        try:
            with urllib.request.urlopen(url, timeout=90) as resp:
                payload = json.load(resp)
            hourly = payload["hourly"]
            return list(zip(hourly["time"], hourly["temperature_2m_previous_day1"]))
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
            last_error = exc
            time.sleep(2 * (attempt + 1))
    raise RuntimeError(last_error)


def have_year(path, year):
    if not path.exists():
        return False
    with path.open(newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            if row["time_local"].startswith(year):
                return True
    return False


def main():
    zone = sys.argv[1]
    year = sys.argv[2]
    place, lat, lon = ZONES[zone]
    start, end = RANGES[year]
    folder = ROOT / "data" / "temps"
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{zone}.csv"
    if have_year(path, year):
        print(f"skip {zone} {year}", flush=True)
        return
    rows = []
    missing = 0
    for stamp, temp in fetch(lat, lon, start, end):
        if temp is None:
            missing += 1
        rows.append(
            {
                "zone": zone,
                "place": place,
                "latitude": lat,
                "longitude": lon,
                "time_local": stamp,
                "temp_f_previous_day": "" if temp is None else temp,
            }
        )
    fresh = not path.exists()
    with path.open("a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS)
        if fresh:
            writer.writeheader()
        writer.writerows(rows)
    print(f"{zone} {year} rows {len(rows)} missing {missing}", flush=True)


if __name__ == "__main__":
    main()
