"""Download PJM rows from the EIA-930 balance files.

The notebook reads data/pjm_hourly.csv. The file is not committed.
Run this from the project root.
"""

import csv
import io
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
DATA.mkdir(exist_ok=True)

EIA_HALVES = [
    f"EIA930_BALANCE_{year}_{half}.csv"
    for year in range(2022, 2027)
    for half in ("Jan_Jun", "Jul_Dec")
]
EIA_URL = "https://www.eia.gov/electricity/gridmonitor/sixMonthFiles/"


def main():
    path = DATA / "pjm_hourly.csv"
    count = 0
    with path.open("w", newline="", encoding="utf-8") as out:
        writer = csv.DictWriter(
            out, fieldnames=["data_date", "hour", "demand_mw", "forecast_mw"]
        )
        writer.writeheader()
        for name in EIA_HALVES:
            print("EIA", name, flush=True)
            with urllib.request.urlopen(EIA_URL + name, timeout=180) as resp:
                text = io.TextIOWrapper(resp, encoding="utf-8", newline="")
                for row in csv.DictReader(text):
                    if row["Balancing Authority"] != "PJM":
                        continue
                    writer.writerow(
                        {
                            "data_date": row["Data Date"],
                            "hour": row["Hour Number"],
                            "demand_mw": row["Demand (MW)"],
                            "forecast_mw": row["Demand Forecast (MW)"],
                        }
                    )
                    count += 1
    print("wrote", path, "rows", count, flush=True)


if __name__ == "__main__":
    main()
