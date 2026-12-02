"""Clean the raw games and weather pulls into one row per Ford Stadium home game, then load SQLite.

Usage:  python scripts/clean_games.py
Reads the newest data/raw/cfbd_games_*.json and data/raw/weather_*.json (never changes them).
Writes data/clean/games.csv and data/clean/data_flags.csv, and replaces the `games` and
`data_flags` tables in db/gameday.db.

Stops (exit 1) on: a blank required field, a date that does not parse, attendance < 0 or > 40,000,
or text in the data that looks like an instruction (CLAUDE.md rules 1-2).
Flags, but keeps: attendance over capacity, the same attendance figure at two games in a season,
and seasons left out of training (decisions.md D8, D9).
"""
import json
import sqlite3

import pandas as pd

from common import CLEAN, DB_PATH, ROOT, STADIUM_CAPACITY, check_text, latest_raw, stop

HARD_MAX_ATTENDANCE = 40000
TEAM = "SMU"
VENUE = "Gerald J. Ford Stadium"
EXCLUDED_SEASONS = {2020: "covid_2020"}  # decisions.md D9
ACC_FIRST_SEASON = 2024
# Repeated attendance figures we checked by hand against box scores (decisions.md D9).
VERIFIED_ATTENDANCE = {(2023, 21490): "Verified 2026-12-01 against box scores: both games reported 21,490."}
def load_games(path):
    data = json.loads(path.read_text(encoding="utf-8"))
    rows = []
    for pull in data["pulls"]:
        for g in pull["games"]:
            if g.get("homeTeam") != TEAM or g.get("neutralSite") or g.get("venue") != VENUE:
                continue
            where = f"{path.name}, game id {g.get('id')}"
            for field in ("homeTeam", "awayTeam", "venue", "notes"):
                check_text(field, g.get(field), where)
            for field in ("id", "season", "startDate", "awayTeam"):
                if g.get(field) in (None, ""):
                    stop(f"{where}: required field '{field}' is blank.")
            try:
                kickoff_utc = pd.Timestamp(g["startDate"])
            except (ValueError, TypeError):
                stop(f"{where}: startDate {g['startDate']!r} is not a date.")
            att = g.get("attendance")
            if att is None or att == "":
                stop(f"{where} ({g['awayTeam']}): attendance is blank.")
            if not isinstance(att, (int, float)) or att < 0 or att > HARD_MAX_ATTENDANCE:
                stop(f"{where} ({g['awayTeam']}): attendance {att!r} is outside 0-{HARD_MAX_ATTENDANCE:,}.")
            kickoff_local = kickoff_utc.tz_convert("America/Chicago")
            rows.append({
                "game_id": g["id"],
                "season": g["season"],
                "week": g.get("week"),
                "season_type": g.get("seasonType"),
                "game_date": kickoff_local.date().isoformat(),
                "kickoff_local": kickoff_local.strftime("%Y-%m-%d %H:%M"),
                "kickoff_hour": kickoff_local.hour + kickoff_local.minute / 60,
                "day_of_week": kickoff_local.day_name(),
                "kickoff_time_tbd": bool(g.get("startTimeTBD")),
                "opponent": g["awayTeam"],
                "opponent_conference": g.get("awayConference"),
                "opponent_division": (g.get("awayClassification") or "").upper() or None,
                "conference_game": bool(g.get("conferenceGame")),
                "smu_points": g.get("homePoints"),
                "opponent_points": g.get("awayPoints"),
                "smu_pregame_elo": g.get("homePregameElo"),
                "opponent_pregame_elo": g.get("awayPregameElo"),
                "reported_attendance": int(att),
                "acc_era": g["season"] >= ACC_FIRST_SEASON,
            })
    if not rows:
        stop(f"no {VENUE} home games found in {path.name}.")
    return pd.DataFrame(rows).sort_values("kickoff_local").reset_index(drop=True)


def load_weather(path):
    """Map local game date -> hourly weather DataFrame (local time)."""
    data = json.loads(path.read_text(encoding="utf-8"))
    frames = []
    for pull in data["pulls"]:
        hourly = pull["response"].get("hourly")
        if not hourly:
            continue
        frames.append(pd.DataFrame(hourly))
    wx = pd.concat(frames).drop_duplicates("time")
    wx["time"] = pd.to_datetime(wx["time"])
    return wx.set_index("time").sort_index()


def game_weather(wx, kickoff_local):
    """Weather at kickoff and over the ~3.5 hour game window."""
    start = pd.Timestamp(kickoff_local).floor("h")
    window = wx.loc[start: start + pd.Timedelta(hours=3)]
    if window.empty or window["temperature_2m"].isna().all():
        return None
    return {
        "temp_f_kickoff": round(float(window["temperature_2m"].iloc[0]), 1),
        "feels_like_f_max": round(float(window["apparent_temperature"].max()), 1),
        "humidity_pct_kickoff": round(float(window["relative_humidity_2m"].iloc[0]), 0),
        "rain_in_game": round(float(window["precipitation"].sum()), 2),
        "wind_mph_max": round(float(window["wind_speed_10m"].max()), 1),
    }


def main():
    games_file = latest_raw("cfbd_games")
    weather_file = latest_raw("weather")
    games = load_games(games_file)
    wx = load_weather(weather_file)

    weather_rows = []
    for _, g in games.iterrows():
        w = game_weather(wx, g["kickoff_local"])
        if w is None:
            stop(f"no weather in {weather_file.name} for {g['game_date']} vs {g['opponent']}. Re-run pull_weather.py.")
        weather_rows.append(w)
    games = pd.concat([games, pd.DataFrame(weather_rows)], axis=1)

    # Training set and flags (kept in the data, never silently dropped).
    games["exclude_reason"] = games["season"].map(EXCLUDED_SEASONS)
    games["use_for_training"] = games["exclude_reason"].isna()

    flags = []
    for _, g in games[games["reported_attendance"] > STADIUM_CAPACITY].iterrows():
        flags.append((g["game_id"], g["game_date"], g["opponent"], "over_capacity",
                      f"Reported {g['reported_attendance']:,} > {STADIUM_CAPACITY:,} seats. Kept: counts tickets, not seats."))
    dupes = games[games.duplicated(["season", "reported_attendance"], keep=False) & games["use_for_training"]]
    for _, g in dupes.iterrows():
        note = VERIFIED_ATTENDANCE.get((g["season"], g["reported_attendance"]))
        flags.append((g["game_id"], g["game_date"], g["opponent"],
                      "duplicate_attendance_verified" if note else "duplicate_attendance",
                      note or f"{g['reported_attendance']:,} also reported for another {g['season']} game. Check a box score."))
    for _, g in games[~games["use_for_training"]].iterrows():
        flags.append((g["game_id"], g["game_date"], g["opponent"], "excluded",
                      f"Left out of training: {g['exclude_reason']} (decisions.md D9)."))
    flags = pd.DataFrame(flags, columns=["game_id", "game_date", "opponent", "flag", "detail"])
    flags["source_file"] = games_file.name

    CLEAN.mkdir(parents=True, exist_ok=True)
    games.to_csv(CLEAN / "games.csv", index=False)
    flags.to_csv(CLEAN / "data_flags.csv", index=False)

    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(DB_PATH) as con:
        games.to_sql("games", con, if_exists="replace", index=False)
        flags.to_sql("data_flags", con, if_exists="replace", index=False)
    con.close()

    print(f"Read   {games_file.relative_to(ROOT)} and {weather_file.relative_to(ROOT)}")
    print(f"Games  {len(games)} Ford Stadium home games, {int(games['use_for_training'].sum())} used for training")
    print(f"Flags  " + ", ".join(f"{k}: {v}" for k, v in flags["flag"].value_counts().items()))
    print(f"Wrote  data/clean/games.csv, data/clean/data_flags.csv, {DB_PATH.relative_to(ROOT)} (tables games, data_flags)")


if __name__ == "__main__":
    main()
