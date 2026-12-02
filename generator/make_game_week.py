"""Make the "game week" file the manager would have one week before a home game: the new raw file
that /plan-game runs on.

HIDDEN FROM THE PLANNING AGENTS (CLAUDE.md rule 3): it knows the actual weather and adds forecast error.

Usage:  python generator/make_game_week.py --game-date 2025-08-30
Writes: data/raw/game_week_<game date>_<opponent>.csv  (one row; never overwrites)

Contains only what is known a week ahead: date, kickoff, opponent, and a weather FORECAST
(actual game weather + realistic error, decisions.md D13). No attendance, sales or results.
"""
import argparse
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
CLEAN = ROOT / "data" / "clean"
SEED = 4336

TEMP_ERROR_SD_F = 4.0       # a 7-day forecast is typically off by a few degrees
WIND_ERROR_SD_MPH = 3.0
RAIN_WRONG_CHANCE = 0.15    # chance the forecast calls rain wrong


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--game-date", required=True, help="local game date, YYYY-MM-DD")
    parser.add_argument("--special-event", default="", help="e.g. Homecoming, Family Weekend (optional)")
    args = parser.parse_args()

    games = pd.read_csv(CLEAN / "games.csv")
    match = games[games.game_date == args.game_date]
    if len(match) != 1:
        sys.exit(f"STOP: no single Ford Stadium home game on {args.game_date} in data/clean/games.csv.")
    g = match.iloc[0]

    slug = re.sub(r"[^a-z0-9]+", "-", g.opponent.lower()).strip("-")
    out = RAW / f"game_week_{g.game_date}_{slug}.csv"
    if out.exists():
        sys.exit(f"STOP: {out.relative_to(ROOT)} already exists. Raw files are never overwritten.")

    rng = np.random.default_rng([SEED, int(g.game_id), 99])
    temp_err = rng.normal(0, TEMP_ERROR_SD_F)
    rained = g.rain_in_game >= 0.05
    if rng.random() < RAIN_WRONG_CHANCE:
        rained = not rained                       # the forecast gets rain wrong
    rain_chance = int(rng.uniform(40, 80) if rained else rng.uniform(0, 30))

    row = {
        "game_date": g.game_date,
        "day_of_week": g.day_of_week,
        "kickoff_local": g.kickoff_local[-5:],
        "opponent": g.opponent,
        "opponent_conference": g.opponent_conference,
        "opponent_division": g.opponent_division,
        "conference_game": bool(g.conference_game),
        "acc_season": bool(g.acc_era),
        "special_event": args.special_event,
        "forecast_made_on": (pd.Timestamp(g.game_date) - pd.Timedelta(days=7)).date().isoformat(),
        "forecast_temp_kickoff_f": round(g.temp_f_kickoff + temp_err),
        "forecast_feels_like_max_f": round(g.feels_like_f_max + temp_err + rng.normal(0, 1.5)),
        "forecast_rain_chance_pct": rain_chance,
        "forecast_wind_mph_max": max(0, round(g.wind_mph_max + rng.normal(0, WIND_ERROR_SD_MPH))),
    }
    pd.DataFrame([row]).to_csv(out, index=False)
    print(f"Wrote {out.relative_to(ROOT)}")
    for k, v in row.items():
        print(f"  {k:<27} {v}")


if __name__ == "__main__":
    main()
