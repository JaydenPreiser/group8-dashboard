"""/plan-game step 3: how many of each item to order for each stand.

Usage:  python scripts/food_plan.py <run folder> [--adjust ITEM=1.10:"reason"] [--adjust STAND:ITEM=0.9:"reason"]
Reads 02_forecast.json and history before the cut-off. Writes 03_food_plan.csv, 03_food_plan.json and logs.

1. Past demand per fan for each item. When an item sold out, sales understate demand, so demand is
   estimated as sold x (minutes stands were open / minutes until it sold out).
2. A ridge model per item: demand per fan vs heat, cold, early/night kickoff, rain, ACC season, rival.
3. Each stand's share of an item from the most recent games.
4. Order size (newsvendor rule): perishable food is ordered to the point where the chance of selling the
   last unit equals (price - cost) / price; drinks, snacks and beer keep, so they are ordered to a 95%
   chance of not selling out (planning_config.json).
"""
import argparse
import math

import numpy as np
import pandas as pd

from plan_lib import (CONFIG, Ridge, features_from_games, features_from_week, history, load_run, log_step,
                      norm_cdf, norm_pdf, norm_ppf, parse_adjustments, run_dir_arg, save_run, write_json)

ITEM_FEATURES = ["heat", "cold", "early", "night", "rain", "acc", "rival"]


def est_demand(sales):
    s = sales.copy()
    open_min = CONFIG["stands_open_minutes"]
    mins = s.sold_out_minutes_after_open.where(s.sold_out.astype(bool))
    factor = (open_min / mins.clip(lower=30)).fillna(1.0).clip(upper=3.0)
    s["demand_est"] = s.units_sold * factor
    return s


def main():
    p = argparse.ArgumentParser()
    p.add_argument("run")
    p.add_argument("--adjust", action="append", help='ITEM=1.1:"reason" or STAND:ITEM=0.9:"reason"')
    args = p.parse_args()
    run = run_dir_arg(args.run)
    state = load_run(run)
    week = state["game"]
    fc = __import__("json").loads((run / "02_forecast.json").read_text(encoding="utf-8"))
    fans = fc["forecast"]["fans_in_seats"]
    fans_rel_sd = fc["forecast"]["fans_uncertainty_sd"] / max(fans, 1)

    h = history(state["cutoff_date"])
    games, menu, stand_menu = h["games"], h["menu"], h["stand_menu"]
    sales = est_demand(h["sales"])
    item_ids = set(menu.item_id)
    keys = item_ids | {f"{s}:{i}" for s, i in zip(stand_menu.stand_id, stand_menu.item_id)}
    adj = parse_adjustments(args.adjust, keys, "food")

    # 1-2: per-fan demand model per item
    per_game = sales.groupby(["game_id", "item_id"]).demand_est.sum().unstack(fill_value=0)
    g = games.set_index("game_id").loc[per_game.index]
    X = features_from_games(g.reset_index())[ITEM_FEATURES].values
    x_new = features_from_week(week)[ITEM_FEATURES].values
    rate, rate_rel_sd, effects = {}, {}, {}
    for item in per_game.columns:
        y = (per_game[item] / g.scanned_fans).values
        m = Ridge().fit(X, y)
        rate[item] = max(float(m.predict(x_new)[0]), 0.0)
        rate_rel_sd[item] = m.resid_sd / max(y.mean(), 1e-6)
        effects[item] = m.effects(ITEM_FEATURES)

    # 3: stand shares from the most recent games
    recent = games.sort_values("game_date").game_id.tail(CONFIG["recent_games_for_stand_share"])
    rs = sales[sales.game_id.isin(recent)]
    share = (rs.groupby(["item_id", "stand_id"]).demand_est.sum()
             / rs.groupby("item_id").demand_est.sum()).rename("share").reset_index()

    # 4: order quantities
    cat = dict(zip(menu.item_id, menu.category))
    perishable = set(CONFIG["perishable_categories"])
    rows = []
    for r in stand_menu.merge(share, on=["stand_id", "item_id"], how="left").fillna({"share": 0}).itertuples():
        c = cat[r.item_id]
        cost = r.price * CONFIG["food_cost_share"][c]
        if c in perishable:
            service = (r.price - cost) / r.price
            rule = f"perishable: order to {service:.0%} (price-cost)/price"
        else:
            service = CONFIG["nonperishable_service_level"]
            rule = f"keeps: order to {service:.0%} chance of not selling out"
        mean = fans * rate[r.item_id] * r.share
        factor, reasons = 1.0, []
        for k in (r.item_id, f"{r.stand_id}:{r.item_id}"):
            if k in adj:
                factor *= adj[k]["factor"]
                reasons.append(f"{k} x{adj[k]['factor']}: {adj[k]['reason']}")
        mean *= factor
        rel = math.sqrt(fans_rel_sd ** 2 + rate_rel_sd[r.item_id] ** 2 + (1 / mean if mean > 0 else 0))
        sd = mean * rel
        z = norm_ppf(service)
        step = CONFIG["order_round_to"]
        order = int(math.ceil(max(mean + z * sd, 0) / step) * step) if mean > 0 else 0
        zq = (order - mean) / sd if sd > 0 else 10.0
        exp_left = sd * (zq * norm_cdf(zq) + norm_pdf(zq)) if sd > 0 else max(order - mean, 0)
        exp_short = exp_left - (order - mean)
        exp_sold = mean - exp_short
        rows.append({
            "stand_id": r.stand_id, "item_id": r.item_id, "category": c, "price": r.price, "unit_cost_est": round(cost, 2),
            "expected_demand": round(mean), "demand_sd": round(sd), "order_units": order,
            "chance_sell_out": round(1 - norm_cdf(zq), 3), "expected_sold": round(exp_sold),
            "expected_leftover": round(exp_left), "expected_waste_units": round(exp_left) if c in perishable else 0,
            "expected_waste_cost": round(exp_left * cost, 2) if c in perishable else 0.0,
            "expected_revenue": round(exp_sold * r.price, 2), "order_cost": round(order * cost, 2),
            "rule": rule, "adjustments": " | ".join(reasons),
        })
    plan = pd.DataFrame(rows).sort_values(["stand_id", "item_id"])
    plan.to_csv(run / "03_food_plan.csv", index=False)

    totals = {
        "fans_in_seats": fans, "order_units": int(plan.order_units.sum()), "order_cost": round(plan.order_cost.sum(), 2),
        "expected_revenue": round(plan.expected_revenue.sum(), 2),
        "expected_waste_units": int(plan.expected_waste_units.sum()), "expected_waste_cost": round(plan.expected_waste_cost.sum(), 2),
        "items_over_10pct_sellout_risk": int((plan.chance_sell_out > 0.10).sum()),
        "expected_spend_per_fan": round(plan.expected_revenue.sum() / fans, 2),
    }
    by_item = plan.groupby("item_id")[["expected_demand", "order_units"]].sum()
    write_json(run, "03_food_plan.json", {
        "totals": totals, "per_fan_rate": {k: round(v, 4) for k, v in rate.items()},
        "item_effects_per_unit": effects, "adjustments": adj, "by_item": by_item.to_dict("index"),
        "history_games": len(games), "stand_share_games": len(recent)})
    state["status"] = "food_planned"
    save_run(run, state)
    log_step(run, "3 food plan (scripts/food_plan.py)",
             f"- {len(plan)} stand-items, {totals['order_units']:,} units, order cost ${totals['order_cost']:,.0f}\n"
             f"- Expected revenue ${totals['expected_revenue']:,.0f} (${totals['expected_spend_per_fan']}/fan); "
             f"expected waste {totals['expected_waste_units']:,} units (${totals['expected_waste_cost']:,.0f})\n"
             f"- Stand-items with >10% chance of selling out: {totals['items_over_10pct_sellout_risk']}\n"
             + "".join(f"- Adjustment {k} x{v['factor']}: {v['reason']}\n" for k, v in adj.items()))
    print(f"Food plan: {totals['order_units']:,} units, ${totals['order_cost']:,.0f} cost, "
          f"expected waste ${totals['expected_waste_cost']:,.0f}. Wrote 03_food_plan.csv")


if __name__ == "__main__":
    main()
