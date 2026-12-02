"""/plan-game step 6: record the manager's decision. The ONLY step that writes a plan to the database.

Usage:  python scripts/approve_plan.py <run folder> --approve --by "Jayden Preiser" [--note "..."]
        python scripts/approve_plan.py <run folder> --reject  --by "Jayden Preiser" --note "why"
Run only after a person has said yes or no in the conversation (CLAUDE.md rule 4). An agent never runs it
on its own. Writes tables plans, plan_food, plan_staff, plan_findings in db/gameday.db and logs.
"""
import argparse
import json
import sqlite3
from datetime import datetime

import pandas as pd

from common import DB_PATH, stop
from plan_lib import load_run, log_step, run_dir_arg, save_run


def review_verdict(run, state):
    """The checker agent's verdict for the last round (None if it has not reviewed yet)."""
    n = state.get("checker_round", 0)
    review = run / f"05_check_round{n}_review.md"
    if not review.exists():
        return None
    first = review.read_text(encoding="utf-8").splitlines()[0].strip()
    return first.replace("Verdict:", "").strip() if first.startswith("Verdict:") else "INVALID"


def decide(run, approve, by, note=""):
    """Record a person's decision. Used by this script and by the dashboard's Approval page."""
    class Args:  # keep the original variable names below
        pass
    args = Args()
    args.approve, args.reject, args.by, args.note = approve, not approve, by.strip(), note.strip()
    if not args.by:
        stop("the name of the person deciding is required.")
    state = load_run(run)

    if state["status"] not in ("checked", "needs_fixes", "flagged"):
        stop(f"run status is '{state['status']}'. A plan can be decided only after a checker round.")
    # The checker agent's review can add conflicts the rules missed, so its verdict is the one that counts.
    n = state.get("checker_round", 0)
    review = run / f"05_check_round{n}_review.md"
    if not review.exists():
        stop(f"{review.name} is missing: the checker agent has not reviewed round {n}.")
    first = review.read_text(encoding="utf-8").splitlines()[0].strip()
    verdict = first.replace("Verdict:", "").strip() if first.startswith("Verdict:") else None
    if verdict not in ("PASS", "CONFLICTS", "FLAGGED_FOR_MANAGER"):
        stop(f"{review.name} must start with 'Verdict: PASS|CONFLICTS|FLAGGED_FOR_MANAGER', found {first!r}.")
    if verdict == "CONFLICTS":
        stop(f"round {n} has conflicts still being fixed. Run the next checker round first.")
    state["status"] = "checked" if verdict == "PASS" else "flagged"
    if args.reject and not args.note.strip():
        stop("a rejection needs --note saying why.")
    if args.approve and state["status"] == "flagged" and not args.note.strip():
        stop("this plan still has conflicts flagged by the checker; approving it needs --note saying why.")

    fc = json.loads((run / "02_forecast.json").read_text(encoding="utf-8"))
    food = pd.read_csv(run / "03_food_plan.csv")
    staff = pd.read_csv(run / "04_staff_plan.csv")
    rounds = sorted(run.glob("05_check_round[0-9].json"))
    last_check = json.loads(rounds[-1].read_text(encoding="utf-8"))
    decision = "approved" if args.approve else "rejected"
    now = datetime.now().isoformat(timespec="seconds")
    week = state["game"]

    plan_row = pd.DataFrame([{
        "run_id": state["run_id"], "game_date": week["game_date"], "opponent": week["opponent"],
        "kickoff_local": week["kickoff_local"], "special_event": week.get("special_event", ""),
        "forecast_feels_like_max_f": float(week["forecast_feels_like_max_f"]),
        "forecast_rain_chance_pct": int(week["forecast_rain_chance_pct"]),
        "input_file": state["input_file"], "decision": decision, "decided_by": args.by, "decided_at": now,
        "note": args.note, "checker_rounds": len(rounds), "checker_verdict": verdict,
        "reported_attendance_forecast": fc["forecast"]["reported_attendance"],
        "show_rate_forecast": fc["forecast"]["show_rate"], "fans_forecast": fc["forecast"]["fans_in_seats"],
        "fans_low": fc["forecast"]["fans_in_seats_80pct_range"][0], "fans_high": fc["forecast"]["fans_in_seats_80pct_range"][1],
        "baseline_attendance": fc["baseline"]["reported_attendance"],
        "backtest_fans_mae_model": fc["backtest"].get("fans_mae_model"),
        "backtest_fans_mae_baseline": fc["backtest"].get("fans_mae_baseline"),
        "data_through": fc["history_used"]["last"],
    }])
    findings = pd.DataFrame(last_check["conflicts"] + last_check["warnings"])
    with sqlite3.connect(DB_PATH) as con:
        for t in ("plans", "plan_food", "plan_staff", "plan_findings"):
            try:
                con.execute(f"DELETE FROM {t} WHERE run_id = ?", [state["run_id"]])
            except sqlite3.OperationalError:
                pass  # table does not exist yet
        plan_row.to_sql("plans", con, if_exists="append", index=False)
        food.assign(run_id=state["run_id"]).to_sql("plan_food", con, if_exists="append", index=False)
        staff.assign(run_id=state["run_id"]).to_sql("plan_staff", con, if_exists="append", index=False)
        if not findings.empty:
            findings.assign(run_id=state["run_id"]).to_sql("plan_findings", con, if_exists="append", index=False)
    con.close()

    state["status"] = decision
    state["decided_by"], state["decided_at"], state["note"] = args.by, now, args.note
    save_run(run, state)
    log_step(run, f"6 manager decision: {decision.upper()}",
             f"- By: {args.by}\n- Note: {args.note or '(none)'}\n- Written to db/gameday.db tables plans, plan_food, plan_staff, plan_findings")
    return f"Plan {decision} by {args.by}. Saved to the database."


def main():
    p = argparse.ArgumentParser()
    p.add_argument("run")
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument("--approve", action="store_true")
    g.add_argument("--reject", action="store_true")
    p.add_argument("--by", required=True, help="the person deciding")
    p.add_argument("--note", default="")
    args = p.parse_args()
    print(decide(run_dir_arg(args.run), args.approve, args.by, args.note))


if __name__ == "__main__":
    main()
