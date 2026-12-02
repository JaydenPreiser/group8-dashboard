"""Generate past game-day concession sales, staffing and gate scans for every Ford Stadium home game.

HIDDEN FROM THE PLANNING AGENTS (CLAUDE.md rule 3). The agents see only the output files in data/raw/,
the same records a real Hospitality manager would have: what was ordered, what sold, what was thrown
out, when items sold out, who worked, how long the lines were, and how many fans scanned in.
The "true" demand and show rate made below are never written out.

Usage:  python generator/generate_history.py
Reads:  data/clean/games.csv (real games, attendance, weather), data/raw/stands_*, menu_*, stand_menu_*
Writes: data/raw/sales_history_<today>.csv, staffing_history_<today>.csv, gate_scans_<today>.csv
Same inputs + same SEED -> the same files (decisions.md D11).
"""
import sys
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
CLEAN = ROOT / "data" / "clean"
SEED = 4336
CAPACITY = 33200

# ---------------------------------------------------------------- the hidden "truth"
# 1) Show rate: share of reported (ticketed) fans who actually come in.
SHOW_BASE = 0.80
RIVALS = {"TCU", "North Texas"}           # Iron Skillet, Safeway Bowl

# 2) Units bought per fan in seats, before game-day effects.
PER_FAN = {
    "HOTDOG": 0.18, "NACHOS": 0.10, "PRETZEL": 0.08, "POPCORN": 0.06, "CANDY": 0.04,
    "BBQSAND": 0.05, "TACOS": 0.04, "ICEPOP": 0.03,
    "SODA": 0.30, "WATER": 0.30, "SPORTS": 0.06, "BEER": 0.33, "PREMBEER": 0.08,
}
PERISHABLE = {"hot_food", "specialty"}     # leftovers are thrown out; everything else goes back to stock

# 3) How fans split across the stands that sell an item. Value stands pull extra traffic.
STAND_WEIGHT = {"V101": 1.3, "V127": 1.3, "V207": 0.8, "TACO": 1.0, "BBQ": 1.0,
                "EAST": 2.0, "WEST": 2.0, "BEER": 1.5}
VALUE_PULL = 1.4

# 4) Stand operations.
STANDS_OPEN_MIN = 90 + 210                 # gates 90 min before kickoff, ~3.5 h game
SHIFT_HOURS = 6.5                          # incl. setup and close
HOURLY_WAGE = 16.00                        # estimate
ITEMS_PER_TRANSACTION = 1.6
SERVICE_PER_WORKER_HR = 55                 # transactions a worker can ring up per hour
PEAK_HOUR_SHARE = 0.38                     # share of a stand's transactions in its busiest hour


def rng_for(game_id, salt):
    return np.random.default_rng([SEED, int(game_id), salt])


def show_rate(g, rng):
    r = SHOW_BASE
    if g.kickoff_hour < 13: r -= 0.04
    if g.feels_like_f_max >= 95: r -= 0.04
    if g.rain_in_game >= 0.05: r -= 0.05
    if g.opponent_division == "FCS": r -= 0.06
    if g.opponent in RIVALS: r += 0.04
    if g.acc_era: r += 0.03
    if g.reported_attendance >= 0.95 * CAPACITY: r += 0.02
    return float(np.clip(r + rng.normal(0, 0.02), 0.6, 0.95))


def demand_multiplier(item, category, g):
    heat = max(0.0, (g.feels_like_f_max - 80) / 10)
    cold = max(0.0, (60 - g.feels_like_f_max) / 10)
    m = 1.0
    if item == "WATER": m *= 1 + 0.35 * heat
    if item == "SODA": m *= 1 + 0.15 * heat
    if item == "SPORTS": m *= 1 + 0.40 * heat
    if item == "ICEPOP": m *= (1 + 0.80 * heat) * (1 - 0.30 * min(cold, 2) / 2)
    if category in ("alcohol",): m *= 1 + 0.10 * heat - 0.10 * cold
    if category in ("hot_food", "specialty"): m *= 1 - 0.08 * heat + 0.15 * cold
    if g.kickoff_hour < 13:
        if category == "alcohol": m *= 0.75
        if category in ("hot_food", "specialty"): m *= 0.85
    elif g.kickoff_hour >= 18:
        if category == "alcohol": m *= 1.15
        if category in ("hot_food", "specialty"): m *= 1.15
    if g.rain_in_game >= 0.05:
        m *= 0.9
        if category in ("hot_food", "specialty"): m *= 1.1
    if g.opponent in RIVALS and category == "alcohol": m *= 1.10
    if g.acc_era: m *= 1.05
    return m


def stand_weights(stand_menu, stands, fill):
    """Weight of each stand for each item; the upper-deck stand gets less traffic when the stadium is not full."""
    sm = stand_menu.merge(stands[["stand_id", "stand_type"]], on="stand_id")
    w = sm["stand_id"].map(STAND_WEIGHT) * np.where(sm["stand_type"] == "value", VALUE_PULL, 1.0)
    w = w * np.where(sm["stand_id"] == "V207", min(1.0, max(0.3, (fill - 0.5) * 2)), 1.0)
    sm = sm.assign(weight=w)
    sm["share"] = sm["weight"] / sm.groupby("item_id")["weight"].transform("sum")
    return sm


def line_wait(transactions, workers):
    """Average and peak line wait (minutes) from a simple queue: busier staff -> longer lines."""
    peak_rate = transactions * PEAK_HOUR_SHARE
    rho = peak_rate / (max(workers, 1) * SERVICE_PER_WORKER_HR)
    if rho >= 0.98:
        peak = 30 + 20 * (rho - 0.98)
    else:
        peak = 1.1 * rho ** 2 / (1 - rho) * 60 / SERVICE_PER_WORKER_HR * 4
    peak = min(peak, 45.0)
    return round(peak * 0.45, 1), round(peak, 1)


# ---------------------------------------------------------------- the manager's past habits
# Each game's order and staffing is what the manager actually did: last normal season's average
# for that stand and item, give or take. This is the "today" we compare our plans against.

def manager_order(prev_avg, prev_sellout_share, first_guess, rng):
    """Last season's average sold, plus a 10% cushion, plus up to 35% more for items that often sold out."""
    if prev_avg is None:
        base = first_guess
    else:
        base = prev_avg * (1.10 + 0.35 * prev_sellout_share)
    return int(max(10, round(base * rng.normal(1.0, 0.12) / 10) * 10))


def newest(stem):
    files = sorted(RAW.glob(f"{stem}_*.csv"))
    if not files:
        sys.exit(f"STOP: no data/raw/{stem}_*.csv")
    return files[-1]


def load_inputs():
    games = pd.read_csv(CLEAN / "games.csv").sort_values("kickoff_local")
    return games, pd.read_csv(newest("stands")), pd.read_csv(newest("menu")), pd.read_csv(newest("stand_menu"))


def simulate(games, stands, menu, stand_menu):
    """Run every game in order. Returns the 3 observable tables plus the hidden truth
    (true fans and true demand per stand and item), which is never written to data/."""
    category = dict(zip(menu.item_id, menu.category))
    sales_rows, staff_rows, scan_rows, truth_rows = [], [], [], []
    season_sold = {}      # (season, stand, item) -> list of units sold
    season_out = {}       # (season, stand, item) -> list of 1/0 sold out
    season_staff = {}     # (season, stand) -> list of workers

    def last_normal_season(season):
        """Most recent earlier season with records, skipping 2020 (the manager would not plan off COVID games)."""
        earlier = [k[0] for k in season_staff if k[0] < season and k[0] != 2020]
        return max(earlier) if earlier else None

    for g in games.itertuples():
        r_show = rng_for(g.game_id, 1)
        rate = show_rate(g, r_show)
        fans = int(min(g.reported_attendance * rate, CAPACITY * 1.02))
        scanned = int(round(fans * rng_for(g.game_id, 2).normal(1.0, 0.01)))
        scan_rows.append({"game_id": g.game_id, "game_date": g.game_date, "scanned_fans": scanned})

        prev = last_normal_season(g.season)
        sm = stand_weights(stand_menu, stands, fans / CAPACITY)
        r = rng_for(g.game_id, 3)
        stand_tx = {}
        for row in sm.itertuples():
            cat = category[row.item_id]
            mean = fans * PER_FAN[row.item_id] * demand_multiplier(row.item_id, cat, g) * row.share
            demand = int(r.poisson(max(mean * r.normal(1.0, 0.08), 0)))
            truth_rows.append({"game_id": g.game_id, "stand_id": row.stand_id, "item_id": row.item_id,
                               "true_demand": demand, "true_fans": fans, "true_show_rate": rate})
            hist = season_sold.get((prev, row.stand_id, row.item_id)) if prev else None
            outs_prev = season_out.get((prev, row.stand_id, row.item_id)) if prev else None
            # First season: the manager guesses from reported attendance with a flat rate.
            first_guess = g.reported_attendance * PER_FAN[row.item_id] * row.share * r.normal(0.9, 0.15)
            ordered = manager_order(np.mean(hist) if hist else None,
                                    np.mean(outs_prev) if outs_prev else 0.0, first_guess, r)
            sold = min(demand, ordered)
            sold_out = demand > ordered
            sold_out_min = int(STANDS_OPEN_MIN * ordered / demand * r.uniform(0.85, 1.0)) if sold_out else None
            leftover = ordered - sold
            sales_rows.append({
                "game_id": g.game_id, "game_date": g.game_date, "stand_id": row.stand_id, "item_id": row.item_id,
                "price": row.price, "units_ordered": ordered, "units_sold": sold,
                "units_wasted": leftover if cat in PERISHABLE else 0,
                "units_returned_to_stock": 0 if cat in PERISHABLE else leftover,
                "sold_out": sold_out, "sold_out_minutes_after_open": sold_out_min,
                "revenue": round(sold * row.price, 2),
            })
            season_sold.setdefault((g.season, row.stand_id, row.item_id), []).append(sold)
            season_out.setdefault((g.season, row.stand_id, row.item_id), []).append(float(sold_out))
            stand_tx[row.stand_id] = stand_tx.get(row.stand_id, 0) + sold / ITEMS_PER_TRANSACTION

        r2 = rng_for(g.game_id, 4)
        for stand_id, tx in stand_tx.items():
            hist = season_staff.get((prev, stand_id)) if prev else None
            if hist:
                workers = max(2, int(round(np.mean(hist) * r2.normal(1.0, 0.10))))
            else:
                guess_tx = tx / rate                      # first season: planned off tickets, not fans
                workers = max(2, int(round(guess_tx * PEAK_HOUR_SHARE / SERVICE_PER_WORKER_HR * r2.normal(1.0, 0.2))))
            avg_wait, peak_wait = line_wait(tx, workers)
            staff_rows.append({
                "game_id": g.game_id, "game_date": g.game_date, "stand_id": stand_id,
                "workers_scheduled": workers, "shift_hours": SHIFT_HOURS, "hourly_wage": HOURLY_WAGE,
                "labor_cost": round(workers * SHIFT_HOURS * HOURLY_WAGE, 2),
                "transactions": int(round(tx)), "avg_wait_min": avg_wait, "peak_wait_min": peak_wait,
            })
            season_staff.setdefault((g.season, stand_id), []).append(workers)

    return (pd.DataFrame(sales_rows), pd.DataFrame(staff_rows), pd.DataFrame(scan_rows), pd.DataFrame(truth_rows))


def main():
    today = date.today().isoformat()
    outs = {n: RAW / f"{n}_{today}.csv" for n in ("sales_history", "staffing_history", "gate_scans")}
    for p in outs.values():
        if p.exists():
            sys.exit(f"STOP: {p.relative_to(ROOT)} already exists. Raw files are never overwritten.")
    sales, staff, scans, _truth = simulate(*load_inputs())
    sales.to_csv(outs["sales_history"], index=False)
    staff.to_csv(outs["staffing_history"], index=False)
    scans.to_csv(outs["gate_scans"], index=False)
    for name, p in outs.items():
        print(f"Wrote {p.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
