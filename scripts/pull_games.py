"""Pull SMU regular- and post-season games from CollegeFootballData.com and save the raw responses.

Usage:  python scripts/pull_games.py --start 2015 --end 2025
Needs CFBD_API_KEY in .env. Saves data/raw/cfbd_games_<today>.json exactly as the API returned it
(one entry per season and season type). Filtering to Ford Stadium home games happens in the cleaning step.
"""
import argparse
import os
import sys

import requests

from common import load_env, write_raw_json

API = "https://api.collegefootballdata.com/games"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--start", type=int, default=2015)
    parser.add_argument("--end", type=int, default=2025)
    parser.add_argument("--team", default="SMU")
    args = parser.parse_args()

    load_env()
    key = os.environ.get("CFBD_API_KEY")
    if not key:
        sys.exit("STOP: CFBD_API_KEY is missing. Copy .env.example to .env and add your free key "
                 "from https://collegefootballdata.com/key")

    headers = {"Authorization": f"Bearer {key}", "Accept": "application/json"}
    pulls = []
    for year in range(args.start, args.end + 1):
        for season_type in ("regular", "postseason"):
            params = {"year": year, "team": args.team, "seasonType": season_type}
            resp = requests.get(API, headers=headers, params=params, timeout=30)
            if resp.status_code == 401:
                sys.exit("STOP: CollegeFootballData rejected the key (401). Check CFBD_API_KEY in .env.")
            resp.raise_for_status()
            games = resp.json()
            pulls.append({"year": year, "seasonType": season_type, "params": params, "games": games})
            print(f"{year} {season_type}: {len(games)} games")

    path = write_raw_json("cfbd_games", {
        "source": "CollegeFootballData.com (https://collegefootballdata.com), used under its Terms & Conditions",
        "team": args.team,
        "pulls": pulls,
    })
    print(f"Saved {path}")


if __name__ == "__main__":
    main()
