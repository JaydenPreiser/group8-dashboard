"""Score a decided /plan-game run against what really happened, and against the old manager's plan.

HIDDEN FROM THE PLANNING AGENTS (CLAUDE.md rule 3): it uses the true demand from the generator.
Runs only after the manager has approved or rejected the plan, so a score can never shape the plan.

Usage:  python generator/score_plan.py work/runs/<run id>
Writes 07_score.json and 07_score.md in the run folder, the plan_scores table in db/gameday.db, and logs.

Both plans face the same true demand for that game:
- our plan: our order and workers, from the run;
- the old manager: her real order and workers for that game (sales_history / staffing_history).
Sold = min(demand, order). Waste = unsold perishables. Waits use the same queue as the history.
"""
import json
import sqlite3
import sys
from datetime import datetime
from pathlib import Path

import pandas as pd

GEN = Path(__file__).resolve().parent
ROOT = GEN.parent
sys.path.insert(0, str(GEN))
sys.path.insert(0, str(ROOT / "scripts"))

import generate_history as gh  # noqa: E402
from plan_lib import CONFIG, load_run, log_step, run_dir_arg, write_json  # noqa: E402
from common import DB_PATH, stop  # noqa: E402


def outcome(orders, truth, workers, cat, cost_share, fans):
    """orders: DataFrame stand_id, item_id, price, units. workers: {stand: n}."""
    d = orders.merge(truth[["stand_id", "item_id", "true_demand"]], on=["stand_id", "item_id"], how="left")
    d["true_demand"] = d.true_demand.fillna(0)
    d["category"] = d.item_id.map(cat)
    d["unit_cost"] = d.price * d.category.map(cost_share)
    d["sold"] = d[["units", "true_demand"]].min(axis=1)
    d["perishable"] = d.category.isin(CONFIG["perishable_categories"])
    d["waste"] = (d.units - d.sold).where(d.perishable, 0)
    d["short"] = d.true_demand - d.sold
    d["sold_out"] = d.true_demand > d.units
    tx = (d.groupby("stand_id").sold.sum() / gh.ITEMS_PER_TRANSACTION)
    waits = {s: gh.line_wait(t, workers.get(s, 0)) for s, t in tx.items()}
    labor = sum(workers.values()) * gh.SHIFT_HOURS * gh.HOURLY_WAGE
    revenue = float((d.sold * d.price).sum())
    cogs = float((d.sold * d.unit_cost).sum())
    waste_cost = float((d.waste * d.unit_cost).sum())
    return {
        "units_ordered": int(d.units.sum()),
        "waste_units": int(d.waste.sum()), "waste_cost": round(waste_cost, 2),
        "sellouts": int(d.sold_out.sum()), "stand_items": len(d),
        "lost_sales_units": int(d.short.sum()), "lost_sales_revenue": round(float((d.short * d.price).sum()), 2),
        "revenue": round(revenue, 2),
        "workers": int(sum(workers.values())), "labor_cost": round(labor, 2),
        "labor_cost_per_fan": round(labor / fans, 2),
        "avg_wait_min": round(sum(w[0] for w in waits.values()) / len(waits), 1),
        "worst_peak_wait_min": max(w[1] for w in waits.values()),
        "stands_over_wait_target": sum(w[1] > CONFIG["peak_wait_target_min"] for w in waits.values()),
        "net_after_food_waste_labor": round(revenue - cogs - waste_cost - labor, 2),
        "per_stand_item": d[["stand_id", "item_id", "units", "true_demand", "sold", "waste", "sold_out"]].to_dict("records"),
        "per_stand_wait": {s: {"workers": workers.get(s, 0), "avg_wait": w[0], "peak_wait": w[1]} for s, w in waits.items()},
    }


def main():
    if len(sys.argv) != 2:
        sys.exit("Usage: python generator/score_plan.py work/runs/<run id>")
    run = run_dir_arg(sys.argv[1])
    state = load_run(run)
    if state["status"] not in ("approved", "rejected"):
        stop(f"run status is '{state['status']}'. Score only after the manager has approved or rejected the plan.")
    week = state["game"]

    games, stands, menu, stand_menu = gh.load_inputs()
    game = games[games.game_date == week["game_date"]]
    if len(game) != 1:
        stop(f"no past game on {week['game_date']} to score against (a future game cannot be scored yet).")
    gid = int(game.game_id.iloc[0])
    _sales, _staff, scans, truth = gh.simulate(games, stands, menu, stand_menu)
    truth = truth[truth.game_id == gid]
    true_fans = int(truth.true_fans.iloc[0])

    with sqlite3.connect(DB_PATH) as con:
        old_sales = pd.read_sql("SELECT stand_id, item_id, price, units_ordered AS units FROM sales WHERE game_id = ?", con, params=[gid])
        old_staff = pd.read_sql("SELECT stand_id, workers_scheduled FROM staffing WHERE game_id = ?", con, params=[gid])
    con.close()
    food = pd.read_csv(run / "03_food_plan.csv")
    staff = pd.read_csv(run / "04_staff_plan.csv")
    fc = json.loads((run / "02_forecast.json").read_text(encoding="utf-8"))
    cat = dict(zip(menu.item_id, menu.category))
    cs = CONFIG["food_cost_share"]

    ours = outcome(food.rename(columns={"order_units": "units"})[["stand_id", "item_id", "price", "units"]],
                   truth, dict(zip(staff.stand_id, staff.workers)), cat, cs, true_fans)
    old = outcome(old_sales, truth, dict(zip(old_staff.stand_id, old_staff.workers_scheduled)), cat, cs, true_fans)

    actual_reported = int(game.reported_attendance.iloc[0])
    scanned = int(scans[scans.game_id == gid].scanned_fans.iloc[0])
    forecast = {
        "fans_forecast": fc["forecast"]["fans_in_seats"], "fans_actual": true_fans, "fans_scanned": scanned,
        "fans_error": fc["forecast"]["fans_in_seats"] - true_fans,
        "fans_in_80pct_range": fc["forecast"]["fans_in_seats_80pct_range"][0] <= true_fans <= fc["forecast"]["fans_in_seats_80pct_range"][1],
        "reported_forecast": fc["forecast"]["reported_attendance"], "reported_actual": actual_reported,
        "reported_error": fc["forecast"]["reported_attendance"] - actual_reported,
        "baseline_reported": fc["baseline"]["reported_attendance"],
        "baseline_error": fc["baseline"]["reported_attendance"] - actual_reported,
    }
    keys = ["waste_units", "waste_cost", "sellouts", "lost_sales_revenue", "revenue", "workers", "labor_cost",
            "labor_cost_per_fan", "avg_wait_min", "worst_peak_wait_min", "stands_over_wait_target", "net_after_food_waste_labor"]
    better_if_lower = {"waste_units", "waste_cost", "sellouts", "lost_sales_revenue", "workers", "labor_cost",
                       "labor_cost_per_fan", "avg_wait_min", "worst_peak_wait_min", "stands_over_wait_target"}
    comparison = []
    for k in keys:
        o, m = ours[k], old[k]
        better = (o < m) if k in better_if_lower else (o > m)
        comparison.append({"measure": k, "our_plan": o, "old_manager": m, "difference": round(o - m, 2),
                           "ours_better": bool(better) if o != m else None})

    out = {"run_id": state["run_id"], "game_date": week["game_date"], "opponent": week["opponent"],
           "scored_at": datetime.now().isoformat(timespec="seconds"), "decision": state["status"],
           "forecast": forecast, "comparison": comparison, "our_plan": ours, "old_manager": old}
    write_json(run, "07_score.json", out)

    labels = {"waste_units": "Food thrown out (units)", "waste_cost": "Food thrown out ($ cost)", "sellouts": "Stand-items that sold out",
              "lost_sales_revenue": "Sales lost to sellouts ($)", "revenue": "Revenue ($)", "workers": "Workers",
              "labor_cost": "Labor cost ($)", "labor_cost_per_fan": "Labor cost per fan ($)", "avg_wait_min": "Average line wait (min)",
              "worst_peak_wait_min": "Worst peak line wait (min)", "stands_over_wait_target": "Stands over 10-min wait",
              "net_after_food_waste_labor": "Revenue minus food, waste and labor ($)"}
    md = [f"# Score: {week['opponent']} {week['game_date']} ({state['run_id']})", "",
          f"Fans in seats: forecast {forecast['fans_forecast']:,}, actual {true_fans:,} (error {forecast['fans_error']:+,}; "
          f"in 80% range: {forecast['fans_in_80pct_range']}).",
          f"Reported attendance: forecast {forecast['reported_forecast']:,}, baseline {forecast['baseline_reported']:,}, actual {actual_reported:,}.", "",
          "| Measure | Our plan | Old manager | Better |", "|---|---|---|---|"]
    for c in comparison:
        md.append(f"| {labels[c['measure']]} | {c['our_plan']:,} | {c['old_manager']:,} | "
                  f"{'ours' if c['ours_better'] else ('old' if c['ours_better'] is False else 'same')} |")
    (run / "07_score.md").write_text("\n".join(md) + "\n", encoding="utf-8")

    row = {"run_id": state["run_id"], "game_date": week["game_date"], "opponent": week["opponent"], **forecast}
    for c in comparison:
        row[f"ours_{c['measure']}"] = c["our_plan"]
        row[f"old_{c['measure']}"] = c["old_manager"]
    with sqlite3.connect(DB_PATH) as con:
        try:
            con.execute("DELETE FROM plan_scores WHERE run_id = ?", [state["run_id"]])
        except sqlite3.OperationalError:
            pass
        pd.DataFrame([row]).to_sql("plan_scores", con, if_exists="append", index=False)
    con.close()
    log_step(run, "7 score against what happened (generator/score_plan.py)",
             "\n".join(md[2:4]) + "\n\n" + "\n".join(md[5:]))
    print("\n".join(md))


if __name__ == "__main__":
    main()
