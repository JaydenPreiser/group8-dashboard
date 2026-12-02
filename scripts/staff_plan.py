"""/plan-game step 4: how many workers each stand needs.

Usage:  python scripts/staff_plan.py <run folder> [--min-workers STAND=n:"reason"]
Reads 03_food_plan.csv and staffing history before the cut-off. Writes 04_staff_plan.csv / .json and logs.

1. Items per transaction, from past sales and transactions.
2. Expected transactions per stand = expected units sold / items per transaction.
3. From each stand's past games: the most transactions per worker that still kept the peak line under
   the target (planning_config.json, 10 minutes). Workers = transactions / that number, rounded up.
4. Expected peak wait: the median of the 5 past games at that stand with the closest transactions per worker.
"""
import argparse
import json
import math

import numpy as np
import pandas as pd

from plan_lib import CONFIG, history, load_run, log_step, run_dir_arg, save_run, write_json
from common import stop


def parse_min_workers(items, stands):
    out = {}
    for raw in items or []:
        try:
            key, rest = raw.split("=", 1)
            n, reason = rest.split(":", 1)
            n = int(n)
        except ValueError:
            stop(f"--min-workers {raw!r} must look like EAST=12:reason")
        key = key.strip().upper()
        if key not in stands:
            stop(f"--min-workers stand {key!r} is not one of {sorted(stands)}")
        if len(reason.strip()) < 10:
            stop(f"--min-workers {key} needs a real reason (10+ characters).")
        out[key] = {"workers": n, "reason": reason.strip()}
    return out


def main():
    p = argparse.ArgumentParser()
    p.add_argument("run")
    p.add_argument("--min-workers", action="append")
    args = p.parse_args()
    run = run_dir_arg(args.run)
    state = load_run(run)
    food = pd.read_csv(run / "03_food_plan.csv")
    fans = json.loads((run / "03_food_plan.json").read_text(encoding="utf-8"))["totals"]["fans_in_seats"]

    h = history(state["cutoff_date"])
    staff, sales = h["staffing"], h["sales"]
    mins = parse_min_workers(args.min_workers, set(h["stands"].stand_id))
    target = CONFIG["peak_wait_target_min"]

    recent = h["games"].sort_values("game_date").game_id.tail(CONFIG["recent_games_for_stand_share"])
    items_per_tx = float(sales[sales.game_id.isin(recent)].units_sold.sum()
                         / staff[staff.game_id.isin(recent)].transactions.sum())
    wage = float(staff.sort_values("game_date").hourly_wage.iloc[-1])
    hours = float(staff.sort_values("game_date").shift_hours.iloc[-1])
    staff = staff.assign(tx_per_worker=staff.transactions / staff.workers_scheduled)
    pooled_ok = staff[staff.peak_wait_min <= target].tx_per_worker.quantile(0.9)

    rows = []
    for stand_id, grp in food.groupby("stand_id"):
        tx = grp.expected_sold.sum() / items_per_tx
        hist = staff[staff.stand_id == stand_id]
        ok_rows = hist[hist.peak_wait_min <= target]
        ok = float(ok_rows.tx_per_worker.quantile(0.9)) if len(ok_rows) >= 5 else float(pooled_ok)
        basis = f"{len(ok_rows)} past games at this stand with peak wait <= {target} min" if len(ok_rows) >= 5 \
            else f"pooled across stands (only {len(ok_rows)} good games here)"
        workers = max(CONFIG["min_workers_per_stand"], math.ceil(tx / ok))
        note = ""
        if stand_id in mins and mins[stand_id]["workers"] > workers:
            workers = mins[stand_id]["workers"]
            note = f"raised to {workers}: {mins[stand_id]['reason']}"
        tpw = tx / workers
        near = hist.iloc[(hist.tx_per_worker - tpw).abs().argsort()[:5]]
        rows.append({
            "stand_id": stand_id, "expected_transactions": round(tx), "workers": workers,
            "transactions_per_worker": round(tpw, 1), "max_tx_per_worker_for_target": round(ok, 1),
            "expected_peak_wait_min": round(float(near.peak_wait_min.median()), 1),
            "expected_avg_wait_min": round(float(near.avg_wait_min.median()), 1),
            "shift_hours": hours, "hourly_wage": wage, "labor_cost": round(workers * hours * wage, 2),
            "basis": basis, "adjustment": note,
        })
    plan = pd.DataFrame(rows)
    plan.to_csv(run / "04_staff_plan.csv", index=False)
    totals = {"workers": int(plan.workers.sum()), "labor_cost": round(plan.labor_cost.sum(), 2),
              "labor_cost_per_fan": round(plan.labor_cost.sum() / fans, 2),
              "worst_expected_peak_wait_min": float(plan.expected_peak_wait_min.max()),
              "stands_over_target": int((plan.expected_peak_wait_min > target).sum()),
              "peak_wait_target_min": target, "items_per_transaction": round(items_per_tx, 2)}
    write_json(run, "04_staff_plan.json", {"totals": totals, "adjustments": mins})
    state["status"] = "staff_planned"
    save_run(run, state)
    log_step(run, "4 staff plan (scripts/staff_plan.py)",
             f"- {totals['workers']} workers, labor ${totals['labor_cost']:,.0f} (${totals['labor_cost_per_fan']}/fan)\n"
             f"- Worst expected peak wait {totals['worst_expected_peak_wait_min']} min (target {target}); "
             f"stands over target: {totals['stands_over_target']}\n"
             + "".join(f"- {k} raised to {v['workers']}: {v['reason']}\n" for k, v in mins.items()))
    print(f"Staff plan: {totals['workers']} workers, ${totals['labor_cost']:,.0f}, worst peak wait "
          f"{totals['worst_expected_peak_wait_min']} min. Wrote 04_staff_plan.csv")


if __name__ == "__main__":
    main()
