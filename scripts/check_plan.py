"""/plan-game step 5: rule checks on the forecast, food plan and staff plan (one checker round).

Usage:  python scripts/check_plan.py <run folder>
Writes 05_check_round<N>.json and logs. Conflicts must be fixed (sent back to an agent); warnings go to
the manager. After planning_config.json "checker_max_rounds" rounds, remaining conflicts are flagged.

Each finding has: id, level (conflict | warning), owner (forecast | food | staff | manager), what, fix.
"""
import json

import pandas as pd

from food_plan import est_demand
from plan_lib import CONFIG, history, load_run, log_step, run_dir_arg, save_run, write_json
from common import stop

MAX_SELLOUT_CHANCE = 0.35
MAX_ORDER_VS_BEST_PAST = 2.0
MAX_WASTE_SHARE = 0.10


def main():
    import sys
    if len(sys.argv) != 2:
        sys.exit("Usage: python scripts/check_plan.py <run folder>")
    run = run_dir_arg(sys.argv[1])
    state = load_run(run)
    for f in ("02_forecast.json", "03_food_plan.csv", "04_staff_plan.csv"):
        if not (run / f).exists():
            stop(f"{f} is missing in {run.name}; run the earlier steps first.")
    rnd = state.get("checker_round", 0) + 1
    max_rounds = CONFIG["checker_max_rounds"]
    if rnd > max_rounds:
        stop(f"already ran {max_rounds} checker rounds; remaining conflicts go to the manager.")

    fc = json.loads((run / "02_forecast.json").read_text(encoding="utf-8"))
    food = pd.read_csv(run / "03_food_plan.csv")
    staff = pd.read_csv(run / "04_staff_plan.csv")
    staff_totals = json.loads((run / "04_staff_plan.json").read_text(encoding="utf-8"))["totals"]
    h = history(state["cutoff_date"])
    games, stand_menu = h["games"], h["stand_menu"]
    sales = est_demand(h["sales"])
    target = CONFIG["peak_wait_target_min"]
    found = []

    def add(fid, level, owner, what, fix):
        found.append({"id": fid, "level": level, "owner": owner, "what": what, "fix": fix})

    # Forecast
    f = fc["forecast"]
    fans = f["fans_in_seats"]
    if not 0 < fans <= CONFIG["stadium_capacity"]:
        add("F1", "conflict", "forecast", f"fans in seats {fans:,} is outside 1-{CONFIG['stadium_capacity']:,}", "re-run the forecast")
    lo, hi = f["fans_in_seats_80pct_range"]
    if (hi - lo) / fans > 0.4:
        add("F2", "warning", "manager", f"wide forecast range {lo:,}-{hi:,} fans", "manager may want a buffer on perishables")
    if not fc.get("backtest", {}).get("model_beats_baseline", False):
        add("F3", "warning", "manager", "the forecast did not beat the simple baseline in the backtest", "treat the forecast with caution")
    for n in fc.get("not_in_model", []):
        add("F4", "warning", "manager", n, "manager decides whether to adjust")

    # Food: completeness
    planned = set(zip(food.stand_id, food.item_id))
    for s, i in zip(stand_menu.stand_id, stand_menu.item_id):
        if (s, i) not in planned:
            add("D1", "conflict", "food", f"{s} sells {i} but has no order", "add the missing order")
    for r in food[(food.order_units <= 0)].itertuples():
        add("D2", "conflict", "food", f"{r.stand_id} {r.item_id} order is {r.order_units}", "order must be > 0 for an item the stand sells")
    # Food: sellout risk and size
    for r in food[food.chance_sell_out > MAX_SELLOUT_CHANCE].itertuples():
        add("D3", "conflict", "food", f"{r.stand_id} {r.item_id}: {r.chance_sell_out:.0%} chance of selling out (limit {MAX_SELLOUT_CHANCE:.0%})",
            f"raise the order (e.g. --adjust {r.stand_id}:{r.item_id}=1.10:reason) or explain why not")
    best = sales.groupby(["stand_id", "item_id"]).demand_est.max()
    for r in food.itertuples():
        b = best.get((r.stand_id, r.item_id))
        if b and r.order_units > MAX_ORDER_VS_BEST_PAST * b:
            add("D4", "conflict", "food", f"{r.stand_id} {r.item_id}: order {r.order_units:,} is over {MAX_ORDER_VS_BEST_PAST}x the most ever demanded ({b:,.0f})",
                "lower the order or justify it")
    per_fan_hist = (sales.groupby("game_id").demand_est.sum() / games.set_index("game_id").scanned_fans).dropna()
    per_fan = food.expected_demand.sum() / fans
    lo_q, hi_q = per_fan_hist.quantile(0.05), per_fan_hist.quantile(0.95)
    if not lo_q * 0.9 <= per_fan <= hi_q * 1.1:
        add("D5", "warning", "manager", f"{per_fan:.2f} items per fan vs past range {lo_q:.2f}-{hi_q:.2f}", "check the forecast and food plan agree")
    waste_share = food.expected_waste_cost.sum() / food.order_cost.sum()
    if waste_share > MAX_WASTE_SHARE:
        add("D6", "warning", "manager", f"expected waste is {waste_share:.0%} of order cost", "consider lower perishable orders")

    # Staff vs food
    ipt = staff_totals["items_per_transaction"]
    for stand_id, grp in food.groupby("stand_id"):
        row = staff[staff.stand_id == stand_id]
        if row.empty:
            add("S1", "conflict", "staff", f"{stand_id} has food but no staff plan", "re-run the staff plan")
            continue
        row = row.iloc[0]
        tx_now = grp.expected_sold.sum() / ipt
        if abs(tx_now - row.expected_transactions) > 0.02 * max(tx_now, 1):
            add("S2", "conflict", "staff", f"{stand_id}: staff plan is for {row.expected_transactions:,} transactions but the current food plan gives {tx_now:,.0f}",
                "re-run scripts/staff_plan.py after any food change")
        if row.workers < CONFIG["min_workers_per_stand"]:
            add("S3", "conflict", "staff", f"{stand_id} has {row.workers} workers", f"minimum is {CONFIG['min_workers_per_stand']}")
        if row.expected_peak_wait_min > target:
            add("S4", "conflict", "staff", f"{stand_id}: expected peak wait {row.expected_peak_wait_min} min (target {target})",
                f"add workers (e.g. --min-workers {stand_id}={row.workers + 2}:reason)")
    lab_hist = (h["staffing"].groupby("game_id").labor_cost.sum() / games.set_index("game_id").scanned_fans).dropna()
    lpf = staff_totals["labor_cost_per_fan"]
    if lpf > lab_hist.quantile(0.95) * 1.1:
        add("S5", "warning", "manager", f"labor ${lpf}/fan is above the past range (95th pct ${lab_hist.quantile(0.95):.2f})",
            "shorter lines cost more staff; manager decides")

    conflicts = [x for x in found if x["level"] == "conflict"]
    verdict = "PASS" if not conflicts else ("CONFLICTS" if rnd < max_rounds else "FLAGGED_FOR_MANAGER")
    result = {"round": rnd, "max_rounds": max_rounds, "verdict": verdict,
              "conflicts": conflicts, "warnings": [x for x in found if x["level"] == "warning"]}
    write_json(run, f"05_check_round{rnd}.json", result)
    state["checker_round"] = rnd
    state["status"] = "checked" if verdict == "PASS" else ("needs_fixes" if verdict == "CONFLICTS" else "flagged")
    save_run(run, state)
    lines = "".join(f"- [{x['level']}] {x['id']} ({x['owner']}): {x['what']}\n" for x in found) or "- no findings\n"
    log_step(run, f"5 checker round {rnd} of {max_rounds} (scripts/check_plan.py): {verdict}", lines)
    print(f"Round {rnd}/{max_rounds}: {verdict}; {len(conflicts)} conflict(s), {len(found) - len(conflicts)} warning(s). "
          f"Wrote 05_check_round{rnd}.json")


if __name__ == "__main__":
    main()
