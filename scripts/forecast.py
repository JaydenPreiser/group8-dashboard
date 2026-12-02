"""/plan-game step 2: forecast reported attendance, show rate and fans in seats.

Usage:  python scripts/forecast.py <run folder> [--adjust FANS=1.05:"reason"]
Uses only games before the game being planned (plan_lib.history). Writes 02_forecast.json and logs.

Model: ridge regression on game features (ACC season, FCS opponent, conference game, rival, early/night
kickoff, heat, cold, rain) plus last normal season's average attendance; a second ridge model for the show
rate (scanned fans / reported attendance). Backtested on each game of the last two seasons before the
cut-off, trained only on games before it, against the proposal's baseline: last season's average for
similar games (same conference / non-conference type).
"""
import argparse

import numpy as np
import pandas as pd

from plan_lib import (CONFIG, GAME_FEATURES, Ridge, features_from_games, features_from_week, history, load_run,
                      log_step, parse_adjustments, run_dir_arg, save_run, write_json)

Z80 = 1.2816


def season_of(date_str):
    d = pd.Timestamp(date_str)
    return d.year if d.month >= 8 else d.year - 1


def prev_season_stats(games, season):
    """Last season before `season` that is in the data (2020 is already excluded upstream)."""
    earlier = games[games.season < season]
    if earlier.empty:
        return None
    last = earlier[earlier.season == earlier.season.max()]
    return last


def baseline_attendance(games, season, conference):
    last = prev_season_stats(games, season)
    if last is None:
        return None
    same = last[last.conference_game == conference]
    return float((same if len(same) else last).reported_attendance.mean())


def add_prev_avg(games):
    games = games.copy()
    games["prev_avg"] = [
        (lambda last: float(last.reported_attendance.mean()) if last is not None else np.nan)(prev_season_stats(games, s))
        for s in games.season]
    return games


def fit_models(train):
    train = add_prev_avg(train).dropna(subset=["prev_avg"])
    X = features_from_games(train)
    att = Ridge().fit(np.c_[X.values, train.prev_avg.values], train.reported_attendance.values)
    show = Ridge().fit(X.values, (train.scanned_fans / train.reported_attendance).values)
    return att, show


def predict(att, show, feats, prev_avg):
    a = float(att.predict(np.c_[feats.values, [[prev_avg]]])[0])
    s = float(np.clip(show.predict(feats.values)[0], 0.5, 1.0))
    return a, s


def backtest(games):
    """Each game in the last two seasons: train on earlier games only, predict, compare with baseline."""
    seasons = sorted(games.season.unique())[-2:]
    rows = []
    for _, g in games[games.season.isin(seasons)].iterrows():
        train = games[games.game_date < g.game_date]
        if len(train) < 20:
            continue
        att_m, show_m = fit_models(train)
        last = prev_season_stats(train, g.season)
        if last is None:
            continue
        feats = features_from_games(pd.DataFrame([g]))
        a, s = predict(att_m, show_m, feats, float(last.reported_attendance.mean()))
        base_a = baseline_attendance(train, g.season, g.conference_game)
        base_show = float((train.scanned_fans / train.reported_attendance).mean())
        rows.append({"game_date": g.game_date, "opponent": g.opponent,
                     "actual_attendance": int(g.reported_attendance), "model_attendance": round(a),
                     "baseline_attendance": round(base_a),
                     "actual_fans": int(g.scanned_fans), "model_fans": round(a * s), "baseline_fans": round(base_a * base_show)})
    bt = pd.DataFrame(rows)
    if bt.empty:
        return bt, {}
    mae = lambda c: float((bt[c] - bt[c.replace("model", "actual").replace("baseline", "actual")]).abs().mean())
    summary = {
        "games_tested": len(bt), "seasons": [int(s) for s in seasons],
        "attendance_mae_model": round(mae("model_attendance")), "attendance_mae_baseline": round(mae("baseline_attendance")),
        "fans_mae_model": round(mae("model_fans")), "fans_mae_baseline": round(mae("baseline_fans")),
        "fans_rmse_model": round(float(np.sqrt(((bt.model_fans - bt.actual_fans) ** 2).mean()))),
    }
    summary["model_beats_baseline"] = summary["fans_mae_model"] < summary["fans_mae_baseline"]
    return bt, summary


def main():
    p = argparse.ArgumentParser()
    p.add_argument("run")
    p.add_argument("--adjust", action="append", help='FANS=1.05:"reason" (forecast agent only, logged)')
    args = p.parse_args()
    run = run_dir_arg(args.run)
    state = load_run(run)
    week = state["game"]
    if state["status"] == "stopped":
        raise SystemExit("STOP: this run stopped at the input check.")

    h = history(state["cutoff_date"])
    games = h["games"].dropna(subset=["scanned_fans"]).sort_values("game_date")
    season = season_of(week["game_date"])
    feats = features_from_week(week)
    last = prev_season_stats(games, season)
    prev_avg = float(last.reported_attendance.mean())

    att_m, show_m = fit_models(games)
    att, show = predict(att_m, show_m, feats, prev_avg)
    cap = CONFIG["stadium_capacity"]
    fans = min(att * show, cap)

    adj = parse_adjustments(args.adjust, {"FANS"}, "forecast")
    if "FANS" in adj:
        fans = min(fans * adj["FANS"]["factor"], cap)

    bt, bt_summary = backtest(games)
    sd = bt_summary.get("fans_rmse_model") or att_m.resid_sd * show
    base_att = baseline_attendance(games, season, week["conference_game"])

    # Most similar past games (same features, nearest on weather), for the manager to sanity-check.
    X = features_from_games(games)
    dist = ((X - feats.iloc[0]) ** 2 * pd.Series({f: (3.0 if f in ("acc", "fcs", "conference") else 1.0) for f in GAME_FEATURES})).sum(axis=1)
    similar = games.loc[dist.nsmallest(5).index, ["game_date", "opponent", "kickoff_local", "feels_like_f_max",
                                                  "reported_attendance", "scanned_fans"]]

    out = {
        "game": {k: week[k] for k in ("game_date", "opponent", "kickoff_local", "special_event")},
        "history_used": {"games": len(games), "first": games.game_date.min(), "last": games.game_date.max(),
                         "cutoff": state["cutoff_date"]},
        "forecast": {
            "reported_attendance": round(att), "show_rate": round(show, 3), "fans_in_seats": round(fans),
            "fans_in_seats_80pct_range": [round(max(0, fans - Z80 * sd)), round(min(cap, fans + Z80 * sd))],
            "fans_uncertainty_sd": round(sd),
        },
        "baseline": {"reported_attendance": round(base_att) if base_att else None,
                     "rule": f"average of {season - 1 if last is not None else '?'} season games of the same type "
                             f"({'conference' if week['conference_game'] else 'non-conference'})",
                     "prev_season_used": int(last.season.iloc[0])},
        "features": feats.iloc[0].round(3).to_dict(),
        "attendance_effects_per_unit": att_m.effects(GAME_FEATURES + ["prev_avg"]),
        "show_rate_effects_per_unit": show_m.effects(GAME_FEATURES),
        "backtest": bt_summary,
        "backtest_games": bt.to_dict("records"),
        "similar_past_games": similar.to_dict("records"),
        "adjustments": adj,
        "not_in_model": [],
    }
    if week.get("special_event"):
        out["not_in_model"].append(
            f"special_event = {week['special_event']}: no past game in our data is marked with events, so the model "
            f"cannot measure its effect. Any change for it must be an explicit, logged adjustment.")
    write_json(run, "02_forecast.json", out)
    state["status"] = "forecast"
    save_run(run, state)

    f, b = out["forecast"], bt_summary
    log_step(run, "2 forecast (scripts/forecast.py)",
             f"- History: {len(games)} games, {out['history_used']['first']} to {out['history_used']['last']} (cut-off {state['cutoff_date']})\n"
             f"- Reported attendance: {f['reported_attendance']:,} (baseline {out['baseline']['reported_attendance']:,})\n"
             f"- Show rate: {f['show_rate']:.1%}  ->  fans in seats: {f['fans_in_seats']:,} "
             f"(80% range {f['fans_in_seats_80pct_range'][0]:,}-{f['fans_in_seats_80pct_range'][1]:,})\n"
             f"- Backtest on {b.get('games_tested')} games ({b.get('seasons')}): fans error {b.get('fans_mae_model'):,} (model) vs "
             f"{b.get('fans_mae_baseline'):,} (baseline). Model beats baseline: {b.get('model_beats_baseline')}\n"
             + "".join(f"- Adjustment {k} x{v['factor']}: {v['reason']}\n" for k, v in adj.items())
             + "".join(f"- Not in model: {n}\n" for n in out["not_in_model"]))
    print(f"Fans in seats: {f['fans_in_seats']:,}  (reported {f['reported_attendance']:,} x show {f['show_rate']:.1%}); "
          f"backtest MAE {b.get('fans_mae_model')} vs baseline {b.get('fans_mae_baseline')}. Wrote 02_forecast.json")


if __name__ == "__main__":
    main()
