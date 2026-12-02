"""Pull hourly Dallas weather from the Open-Meteo archive for every SMU home game date.

Usage:  python scripts/pull_weather.py            (uses the newest data/raw/cfbd_games_*.json)
No key needed. Saves data/raw/weather_<today>.json exactly as returned, one entry per game date.
Weather data by Open-Meteo.com, CC BY 4.0.
"""
import json
import sys
from datetime import date, timedelta

import requests

from common import STADIUM_LAT, STADIUM_LON, latest_raw, write_raw_json

API = "https://archive-api.open-meteo.com/v1/archive"
HOURLY = "temperature_2m,apparent_temperature,relative_humidity_2m,precipitation,wind_speed_10m"


def home_game_dates(games_file):
    """Dates (YYYY-MM-DD, as given by the API) of SMU home games that were not at a neutral site."""
    data = json.loads(games_file.read_text(encoding="utf-8"))
    dates = set()
    for pull in data["pulls"]:
        for g in pull["games"]:
            home = g.get("homeTeam") or g.get("home_team")
            neutral = g.get("neutralSite", g.get("neutral_site"))
            start = g.get("startDate") or g.get("start_date")
            if home == data["team"] and not neutral and start:
                dates.add(start[:10])  # UTC date; we pull a 2-day window below to cover evening kickoffs
    return sorted(dates)


def main():
    games_file = latest_raw("cfbd_games")
    dates = home_game_dates(games_file)
    if not dates:
        sys.exit(f"STOP: no home games found in {games_file.name}.")
    print(f"{len(dates)} home game dates from {games_file.name}")

    pulls = []
    for d in dates:
        # Kickoff times are stored in UTC, so a 7 pm Dallas game shows the next day.
        # Pull the day before through the given date in local time to be safe.
        day = date.fromisoformat(d)
        params = {
            "latitude": STADIUM_LAT, "longitude": STADIUM_LON,
            "start_date": (day - timedelta(days=1)).isoformat(), "end_date": d,
            "hourly": HOURLY, "temperature_unit": "fahrenheit", "wind_speed_unit": "mph",
            "precipitation_unit": "inch", "timezone": "America/Chicago",
        }
        resp = requests.get(API, params=params, timeout=30)
        resp.raise_for_status()
        pulls.append({"game_date_utc": d, "params": params, "response": resp.json()})
        print(f"  {d}: ok")

    path = write_raw_json("weather", {
        "source": "Weather data by Open-Meteo.com (https://open-meteo.com), CC BY 4.0",
        "games_file": games_file.name,
        "pulls": pulls,
    })
    print(f"Saved {path}")


if __name__ == "__main__":
    main()
