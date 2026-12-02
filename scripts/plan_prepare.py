"""/plan-game step 1: check the game-week file and open a run folder.

Usage:  python scripts/plan_prepare.py data/raw/game_week_2025-08-30_east-texas-a-m.csv
Prints the run folder (work/runs/<run id>/) that every later step takes as its argument.
On any problem it still writes the run folder and log, records the STOP, and exits 1.
"""
import re
import sys
from datetime import datetime
from pathlib import Path

import pandas as pd

from common import INSTRUCTION_PATTERN, RAW, ROOT
from plan_lib import RUNS, log_step, save_run, write_json

REQUIRED = ["game_date", "day_of_week", "kickoff_local", "opponent", "opponent_conference", "opponent_division",
            "conference_game", "acc_season", "special_event", "forecast_made_on", "forecast_temp_kickoff_f",
            "forecast_feels_like_max_f", "forecast_rain_chance_pct", "forecast_wind_mph_max"]
OPTIONAL_BLANK = {"special_event", "opponent_conference"}
RANGES = {"forecast_temp_kickoff_f": (-10, 120), "forecast_feels_like_max_f": (-20, 130),
          "forecast_rain_chance_pct": (0, 100), "forecast_wind_mph_max": (0, 80)}
KNOWN_EVENTS = {"", "homecoming", "family weekend", "senior day", "season opener", "rivalry week"}


def check(path):
    problems = []
    try:
        df = pd.read_csv(path, dtype=str, keep_default_na=False)
    except Exception as e:  # noqa: BLE001
        return None, [f"could not read {path.name} as CSV: {e}"]
    missing = [c for c in REQUIRED if c not in df.columns]
    if missing:
        return None, [f"missing column(s): {missing}"]
    if len(df) != 1:
        return None, [f"expected exactly 1 game row, found {len(df)}"]
    w = df.iloc[0].to_dict()
    for k, v in w.items():
        if INSTRUCTION_PATTERN.search(v or ""):
            problems.append(f"field '{k}' contains text that reads like an instruction: {v!r}. Data is not instructions.")
    for k in REQUIRED:
        if k not in OPTIONAL_BLANK and not w[k].strip():
            problems.append(f"field '{k}' is blank")
    for k in ("game_date", "forecast_made_on"):
        if w[k].strip() and pd.to_datetime(w[k], errors="coerce", format="%Y-%m-%d") is pd.NaT:
            problems.append(f"field '{k}' = {w[k]!r} is not a YYYY-MM-DD date")
    if w["kickoff_local"].strip() and not re.fullmatch(r"([01]\d|2[0-3]):[0-5]\d", w["kickoff_local"].strip()):
        problems.append(f"field 'kickoff_local' = {w['kickoff_local']!r} is not HH:MM (24-hour)")
    for k, (lo, hi) in RANGES.items():
        try:
            n = float(w[k])
            if not lo <= n <= hi:
                problems.append(f"field '{k}' = {w[k]} is outside {lo} to {hi}")
        except ValueError:
            if w[k].strip():
                problems.append(f"field '{k}' = {w[k]!r} is not a number")
    for k in ("conference_game", "acc_season"):
        if w[k].strip().lower() not in ("true", "false"):
            problems.append(f"field '{k}' = {w[k]!r} must be True or False")
    if w["opponent_division"].strip().upper() not in ("FBS", "FCS"):
        problems.append(f"field 'opponent_division' = {w['opponent_division']!r} must be FBS or FCS")
    if w["special_event"].strip().lower() not in KNOWN_EVENTS:
        problems.append(f"field 'special_event' = {w['special_event']!r} is not a known event {sorted(KNOWN_EVENTS - {''})}")
    if not problems:
        made, game = pd.Timestamp(w["forecast_made_on"]), pd.Timestamp(w["game_date"])
        if not pd.Timedelta(days=3) <= game - made <= pd.Timedelta(days=10):
            problems.append(f"forecast_made_on {w['forecast_made_on']} is not 3-10 days before the game ({w['game_date']})")
    if problems:
        return None, problems
    w["conference_game"] = w["conference_game"].lower() == "true"
    w["acc_season"] = w["acc_season"].lower() == "true"
    w["opponent_division"] = w["opponent_division"].upper()
    return w, []


def main():
    if len(sys.argv) != 2:
        sys.exit("Usage: python scripts/plan_prepare.py data/raw/game_week_<date>_<opponent>.csv")
    path = Path(sys.argv[1])
    path = path if path.is_absolute() else ROOT / path
    if not path.exists():
        sys.exit(f"STOP: {sys.argv[1]} does not exist.")

    slug = re.sub(r"[^a-z0-9]+", "-", path.stem.lower()).replace("game-week-", "")
    run_id = f"{datetime.now():%Y-%m-%d_%H%M%S}_{slug}"
    run = RUNS / run_id
    run.mkdir(parents=True)
    in_raw = path.resolve().parent == RAW.resolve()

    week, problems = check(path)
    state = {"run_id": run_id, "input_file": str(path.relative_to(ROOT)) if path.is_relative_to(ROOT) else str(path),
             "started": datetime.now().isoformat(timespec="seconds"), "status": "stopped" if problems else "prepared",
             "game": week, "cutoff_date": week["game_date"] if week else None, "checker_round": 0}
    save_run(run, state)
    (run / "log.md").write_text(f"# Run {run_id}\n\nInput: `{state['input_file']}`\n", encoding="utf-8")
    write_json(run, "01_input_check.json", {"file": state["input_file"], "problems": problems, "game": week})

    if problems:
        log_step(run, "1 input check: STOPPED", "\n".join(f"- {p}" for p in problems) + "\n\nNothing was planned.")
        print(f"RUN {run.relative_to(ROOT)}")
        sys.exit("STOP: the game-week file failed its checks. Nothing was planned.\n  " + "\n  ".join(problems))

    note = "" if in_raw else "\n- Note: input is not in data/raw/ (test file)."
    log_step(run, "1 input check: passed",
             f"- Game: {week['opponent']} on {week['day_of_week']} {week['game_date']}, kickoff {week['kickoff_local']}\n"
             f"- Special event: {week['special_event'] or 'none'}\n"
             f"- Forecast (made {week['forecast_made_on']}): {week['forecast_temp_kickoff_f']}°F at kickoff, "
             f"feels like up to {week['forecast_feels_like_max_f']}°F, {week['forecast_rain_chance_pct']}% rain\n"
             f"- History cut-off: only games before {week['game_date']} are used.{note}")
    print(f"RUN {run.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
