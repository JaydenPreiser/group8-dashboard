"""Game-Day Planner dashboard for the SMU Hospitality manager.

Run:  streamlit run app/app.py
Reads the class MySQL database when .streamlit/secrets.toml holds the five DB_ values (cloud bonus), otherwise
the local db/gameday.db; plus work/runs/ (plans waiting for approval, and the checker's reviews).
"""
import json
import sqlite3
import sys
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
DB = ROOT / "db" / "gameday.db"
RUNS = ROOT / "work" / "runs"
CONFIG = json.loads((ROOT / "planning_config.json").read_text(encoding="utf-8"))
TARGET = CONFIG["peak_wait_target_min"]

st.set_page_config(page_title="Game-Day Planner · Ford Stadium", page_icon="🏈", layout="wide",
                   initial_sidebar_state="expanded")


# ------------------------------------------------------------------ data
def cloud_settings():
    """The five DB_ values from .streamlit/secrets.toml, or None if any is empty (then the local database is used)."""
    from cloud_db import KEYS
    try:
        cfg = {k: str(st.secrets.get(k, "")).strip() for k in KEYS}
    except Exception:  # noqa: BLE001 - no secrets file
        return None
    return cfg if all(cfg.values()) else None


CLOUD = cloud_settings()


@st.cache_resource
def cloud_engine():
    """One small connection pool for the whole app, not one per rerun (Cloud Bonus Guide, Stage 2)."""
    from cloud_db import make_engine
    return make_engine(CLOUD)


@st.cache_data(ttl=60)
def q(sql, params=()):
    try:
        if CLOUD:
            df = pd.read_sql(sql.replace("?", "%s"), cloud_engine(), params=tuple(params) or None)
            return df.drop(columns="_row", errors="ignore")  # row-number key the class server requires
        with sqlite3.connect(DB) as con:
            return pd.read_sql(sql, con, params=params)
    except Exception:  # noqa: BLE001 - table not created yet
        return pd.DataFrame()


def names():
    stands = q("SELECT stand_id, stand_name, location FROM stands")
    items = q("SELECT item_id, item_name, category FROM menu")
    return dict(zip(stands.stand_id, stands.stand_name)), dict(zip(stands.stand_id, stands.location)), \
        dict(zip(items.item_id, items.item_name)), dict(zip(items.item_id, items.category))


def pending_runs():
    """Runs the checker has finished with, waiting for the manager (local files only)."""
    from approve_plan import review_verdict
    from plan_lib import load_run
    out = []
    if not RUNS.exists():
        return out
    for d in sorted(RUNS.iterdir(), reverse=True):
        if not (d / "run.json").exists():
            continue
        s = load_run(d)
        if s["status"] in ("checked", "needs_fixes", "flagged") and review_verdict(d, s) in ("PASS", "FLAGGED_FOR_MANAGER"):
            out.append((d, s))
    return out


def plan_from_run(d, s):
    """Build the same shape as a decided plan, from a run folder."""
    fc = json.loads((d / "02_forecast.json").read_text(encoding="utf-8"))
    n = s["checker_round"]
    check = json.loads((d / f"05_check_round{n}.json").read_text(encoding="utf-8"))
    from approve_plan import review_verdict
    w = s["game"]
    plan = {"run_id": s["run_id"], "game_date": w["game_date"], "opponent": w["opponent"], "kickoff_local": w["kickoff_local"],
            "special_event": w.get("special_event", ""), "forecast_feels_like_max_f": float(w["forecast_feels_like_max_f"]),
            "forecast_rain_chance_pct": int(w["forecast_rain_chance_pct"]), "decision": "waiting", "decided_by": "", "decided_at": "",
            "note": "", "checker_rounds": n, "checker_verdict": review_verdict(d, s),
            "reported_attendance_forecast": fc["forecast"]["reported_attendance"], "show_rate_forecast": fc["forecast"]["show_rate"],
            "fans_forecast": fc["forecast"]["fans_in_seats"], "fans_low": fc["forecast"]["fans_in_seats_80pct_range"][0],
            "fans_high": fc["forecast"]["fans_in_seats_80pct_range"][1], "baseline_attendance": fc["baseline"]["reported_attendance"],
            "backtest_fans_mae_model": fc["backtest"].get("fans_mae_model"), "backtest_fans_mae_baseline": fc["backtest"].get("fans_mae_baseline"),
            "data_through": fc["history_used"]["last"], "forecast_made_on": w["forecast_made_on"]}
    return {"plan": plan, "food": pd.read_csv(d / "03_food_plan.csv"), "staff": pd.read_csv(d / "04_staff_plan.csv"),
            "findings": pd.DataFrame(check["conflicts"] + check["warnings"]), "run_dir": d}


def all_plans():
    """Decided plans from the database plus plans waiting for approval, newest game first."""
    plans = []
    decided = q("SELECT * FROM plans ORDER BY game_date DESC, decided_at DESC")
    for _, p in decided.iterrows():
        plans.append(("db", p.run_id, p.game_date, p.opponent, p.decision))
    for d, s in pending_runs():
        plans.append(("run", str(d), s["game"]["game_date"], s["game"]["opponent"], "waiting"))
    return sorted(plans, key=lambda x: (x[2], x[4] == "waiting"), reverse=True)


def load_plan(choice):
    kind, key = choice[0], choice[1]
    if kind == "run":
        from plan_lib import load_run
        d = Path(key)
        return plan_from_run(d, load_run(d))
    p = q("SELECT * FROM plans WHERE run_id = ?", (key,)).iloc[0].to_dict()
    p["forecast_made_on"] = (pd.Timestamp(p["game_date"]) - pd.Timedelta(days=7)).date().isoformat()
    return {"plan": p, "food": q("SELECT * FROM plan_food WHERE run_id = ?", (key,)),
            "staff": q("SELECT * FROM plan_staff WHERE run_id = ?", (key,)),
            "findings": q("SELECT * FROM plan_findings WHERE run_id = ?", (key,)), "run_dir": RUNS / key}


def checker_review(run_dir, rounds):
    """The checker agent's own conflicts and warnings from its last review (05_check_round<N>_review.md).

    The rule-check script's findings are in the database; the agent's review is only in the run folder,
    so it is read from there. Returns {"conflicts": [...], "warnings": [...]}, each item {"title", "details"}.
    The text is shown as data, never acted on.
    """
    import re
    out = {"conflicts": [], "warnings": []}
    try:
        f = Path(run_dir) / f"05_check_round{int(rounds)}_review.md"
        text = f.read_text(encoding="utf-8")
    except (OSError, ValueError, TypeError):
        return out
    section = None
    for line in text.splitlines():
        if line.startswith("## "):
            h = line[3:].strip().lower()
            section = "conflicts" if h.startswith("conflict") else "warnings" if h.startswith("warning") else None
            continue
        m = re.match(r"^(?:-|\d+\.)\s+\*\*(.+?)\*\*\s*(.*)$", line)
        if section and m:
            title, details = m.group(1).strip(), m.group(2).strip()
            if not title.endswith((".", "?", "!")) and details:
                # The bold part is only a label such as "W8 (staff, record-keeping)": add its first sentence.
                first = re.split(r"(?<=[.!?])\s+(?=[A-Z(])", details, maxsplit=1)[0]
                title = f"{title}: {first}"
            out[section].append({"title": title, "details": details})
    return out


def plain(text):
    """Swap internal codes for the manager's words (display only; stored data is unchanged)."""
    swaps = {"(FLAGGED_FOR_MANAGER)": "(left for the manager to decide)", "FLAGGED_FOR_MANAGER": "left for the manager to decide",
             "special_event = ": "Special event ", "special_event": "special event", "CONFLICTS": "conflicts found",
             "PASS": "passed"}
    for a, b in swaps.items():
        text = text.replace(a, b)
    return text


def md_safe(text):
    """Stop Streamlit reading dollar amounts as math."""
    return str(text).replace("$", "\\$")


def nice_date(d):
    return pd.Timestamp(d).strftime("%a %-d %b %Y") if sys.platform != "win32" else pd.Timestamp(d).strftime("%a %#d %b %Y")


def nice_time(t):
    return pd.Timestamp(f"2000-01-01 {t}").strftime("%I:%M %p").lstrip("0").lower()


def pick_game():
    plans = all_plans()
    if not plans:
        st.info("No plans yet. Run `/plan-game data/raw/game_week_<date>_<opponent>.csv` in Claude Code to make one.")
        st.stop()
    status_word = {"approved": "approved", "rejected": "rejected", "waiting": "waiting for approval"}
    labels = [f"{nice_date(p[2])} vs {p[3]} ({status_word.get(p[4], p[4])})" for p in plans]
    # The picker sits at the top of the page (not the sidebar) and the chosen game is kept by run id in
    # session state, so it stays the same when the manager moves between pages (outside user test, D23).
    ids = [p[1] for p in plans]
    keep = st.session_state.get("game_run")
    start = ids.index(keep) if keep in ids else 0
    i = st.selectbox("Which game?", range(len(plans)), index=start, format_func=lambda k: labels[k],
                     help="The game you pick stays picked on every page.")
    st.session_state["game_run"] = ids[i]
    return load_plan(plans[i])


def data_footer(p):
    st.caption(f"Data: past games through **{nice_date(p['data_through'])}** · weather forecast made "
               f"**{nice_date(p['forecast_made_on'])}** · plan run `{p['run_id']}`. Sources: games and attendance "
               f"CollegeFootballData.com; weather Open-Meteo.com (CC BY 4.0); concession sales and staffing are generated for this project.")


def cannot_tell(p):
    lines = [
        "**What this plan cannot tell you**",
        "- The sales history is generated for this project, not SMU's real sales, so the per-fan numbers are illustrations.",
        "- The weather can change after the forecast date; re-run the plan if the forecast moves a lot.",
        "- The plan covers 8 representative stands, not all of Ford Stadium's 130 concession locations.",
        "- Walk-up crowds, team performance during the season and opponent travel are not in the data.",
    ]
    if p.get("special_event"):
        lines.insert(1, f"- **{p['special_event']}:** no past game in our data is marked as {p['special_event']}, so its effect "
                        f"on crowd and spending is not in these numbers. Add a buffer yourself if you expect one.")
    st.info("\n".join(lines))


def status_banner(p, n_open=0):
    if p["decision"] == "approved":
        st.success(md_safe(plain(f"Approved by {p['decided_by']} on {nice_date(p['decided_at'][:10])}" + (f": {p['note']}" if p["note"] else ""))))
    elif p["decision"] == "rejected":
        st.info(md_safe(plain(f"Rejected by {p['decided_by']} on {nice_date(p['decided_at'][:10])}: {p['note']}")))
    else:
        st.warning("Waiting for your approval. Open **Approve a plan** in the sidebar.")
    if p["checker_verdict"] == "FLAGGED_FOR_MANAGER":
        what = f"{n_open} conflict{'s' if n_open != 1 else ''}" if n_open else "some conflicts"
        if p["decision"] == "waiting":
            st.warning(f"The checker could not clear {what} in {p['checker_rounds']} rounds. Read **Checker notes for you** below before approving.")
        else:
            # Already decided: the open items were reviewed then, so a short note is enough (D24).
            st.caption(f"The checker left {what} open after {p['checker_rounds']} rounds; the manager saw "
                       f"{'it' if n_open == 1 else 'them'} before this plan was {p['decision']}. Details are under "
                       f"**Checker notes** at the bottom of the page.")


def checker_notes(data, folded=False):
    """Everything the checker raised for the manager: the agent's open conflicts and warnings, then the rule check.

    folded=True (a plan already approved or rejected) puts it all in one closed section: nothing is dropped,
    because CLAUDE.md rule 8 says open conflicts reach the manager, but it no longer crowds the page (D24).
    """
    p = data["plan"]
    review = checker_review(data["run_dir"], p["checker_rounds"])
    script = data["findings"]
    if not (review["conflicts"] or review["warnings"] or len(script)):
        return
    if folded:
        n_c, n_w = len(review["conflicts"]), len(review["warnings"]) + len(script)
        parts = ([f"{n_c} open conflict{'s' if n_c != 1 else ''}"] if n_c else []) +                 ([f"{n_w} warning{'s' if n_w != 1 else ''}"] if n_w else [])
        with st.expander(f"Checker notes: {', '.join(parts)}, reviewed before this plan was {p['decision']}"):
            for c in review["conflicts"]:
                st.markdown(f"**Open conflict: {md_safe(c['title'])}** {md_safe(c['details'])}")
            for w in review["warnings"]:
                st.markdown(f"**{md_safe(w['title'])}** {md_safe(w['details'])}")
            for f in script.itertuples():
                st.markdown(f"**Rule check:** {md_safe(plain(f.what))}")
        return
    st.subheader("Checker notes for you")
    for c in review["conflicts"]:
        # Neutral box, not red: the manager must see it (rule 8), but it is a note to check, not a crash (D25).
        st.info(f"**Open conflict: {md_safe(c['title'])}**\n\n{md_safe(c['details'])}")
    if review["warnings"]:
        with st.container(border=True):
            st.markdown(f"**Warnings from the checker** (round {p['checker_rounds']} of {CONFIG['checker_max_rounds']})")
            st.markdown("\n".join(f"- {md_safe(w['title'])}" for w in review["warnings"]))
            with st.expander("Why the checker raised these"):
                for w in review["warnings"]:
                    st.markdown(f"**{md_safe(w['title'])}** {md_safe(w['details'])}")
    for f in script.itertuples():
        (st.info if f.level == "conflict" else st.caption)(
            f"{'Rule check, conflict' if f.level == 'conflict' else 'Rule check'}: {md_safe(plain(f.what))}")


# ------------------------------------------------------------------ pages
def page_plan():
    data = pick_game()
    p, food, staff = data["plan"], data["food"], data["staff"]
    sname, sloc, iname, _ = names()
    event = f" · {p['special_event']}" if p.get("special_event") else ""
    st.title(f"{p['opponent']} · {nice_date(p['game_date'])}")
    st.caption(f"Kickoff {nice_time(p['kickoff_local'])}{event} · forecast feels like up to "
               f"{p['forecast_feels_like_max_f']:.0f}°F, {p['forecast_rain_chance_pct']}% chance of rain")
    status_banner(p, len(checker_review(data["run_dir"], p["checker_rounds"])["conflicts"]))

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Expected fans in seats", f"{p['fans_forecast']:,.0f}", help="Fans who actually come in, not tickets")
    c1.caption(f"Likely {p['fans_low']:,.0f} to {p['fans_high']:,.0f}")
    c2.metric("Items to order", f"{food.order_units.sum():,.0f}")
    c2.caption(f"Food cost about ${food.order_cost.sum():,.0f}")
    c3.metric("Workers to schedule", f"{staff.workers.sum():,.0f}")
    c3.caption(f"Labor about ${staff.labor_cost.sum():,.0f}")
    worst = staff.expected_peak_wait_min.max()
    c4.metric("Longest expected line", f"{worst:.1f} min")
    c4.caption(f"Target: under {TARGET} min at the busiest time · "
               + (f"{TARGET - worst:.1f} min to spare" if worst < TARGET else "**over target**"))

    st.subheader("What each stand needs")
    by_stand = food.groupby("stand_id").agg(items=("order_units", "sum"), sellout=("chance_sell_out", "max")).reset_index()
    t = staff.merge(by_stand, on="stand_id")
    t = pd.DataFrame({
        "Stand": t.stand_id.map(sname), "Where": t.stand_id.map(sloc), "Workers": t.workers,
        "Items to order": t["items"], "Busiest line (min)": t.expected_peak_wait_min,
        "Highest sell-out chance": (t.sellout * 100).round(0).astype(int).astype(str) + "%",
    }).sort_values("Items to order", ascending=False)
    st.dataframe(t, hide_index=True, width="stretch")

    if p["decision"] == "waiting":
        checker_notes(data)
        cannot_tell(p)
    else:
        cannot_tell(p)
        checker_notes(data, folded=True)
    data_footer(p)


def page_forecast():
    data = pick_game()
    p = data["plan"]
    st.title(f"Crowd forecast: {p['opponent']}, {nice_date(p['game_date'])}")
    c1, c2, c3 = st.columns(3)
    c1.metric("Expected fans in seats", f"{p['fans_forecast']:,.0f}")
    c1.caption(f"Likely {p['fans_low']:,.0f} to {p['fans_high']:,.0f} (8 in 10 games fall in this range)")
    c2.metric("Expected tickets (reported attendance)", f"{p['reported_attendance_forecast']:,.0f}",
              delta=f"{p['reported_attendance_forecast'] - p['baseline_attendance']:+,.0f} vs last season's average",
              delta_color="off")
    c3.metric("Share of ticket holders who come", f"{p['show_rate_forecast']:.0%}")

    st.subheader("How past home games compare")
    g = q("SELECT g.game_date, g.season, g.opponent, g.reported_attendance, s.scanned_fans FROM games g "
          "JOIN gate_scans s USING (game_id) WHERE g.use_for_training = 1 AND g.game_date < ?", (p["game_date"],))
    g["kind"] = "Past game: fans scanned in"
    now = pd.DataFrame([{"game_date": p["game_date"], "opponent": p["opponent"], "scanned_fans": p["fans_forecast"],
                         "kind": "This game: forecast"}])
    chart_df = pd.concat([g[["game_date", "opponent", "scanned_fans", "kind"]], now], ignore_index=True)
    chart_df["game_date"] = pd.to_datetime(chart_df.game_date)
    # One slot per season (football runs Aug-Nov, so calendar dates would put year ticks between seasons):
    # games sit side by side inside their season's slot, in date order.
    chart_df["Season"] = chart_df.game_date.dt.year
    chart_df = chart_df.sort_values("game_date")
    k = chart_df.groupby("Season").cumcount()
    n = chart_df.groupby("Season").Season.transform("size")
    chart_df["x"] = chart_df.Season + (k + 1) / (n + 1) - 0.5
    chart_df["Date"] = chart_df.game_date.dt.strftime("%b %d, %Y")
    seasons = sorted(chart_df.Season.unique())
    x_enc = alt.X("x:Q", title="Season", scale=alt.Scale(domain=[seasons[0] - 0.5, seasons[-1] + 0.5], nice=False),
                  axis=alt.Axis(values=seasons, format="d", grid=False))
    # Both layers share one y-axis; give both the same title and format or Vega mixes them up.
    y_axis = alt.Axis(format=",.0f", title="Fans in seats", minExtent=55, titlePadding=10)
    pts = alt.Chart(chart_df).mark_circle(size=70, opacity=0.9).encode(
        x=x_enc,
        y=alt.Y("scanned_fans:Q", scale=alt.Scale(zero=False), axis=y_axis),
        color=alt.Color("kind:N", title=None, legend=alt.Legend(orient="top"), scale=alt.Scale(range=["#8a94a6", "#d1495b"])),
        tooltip=[alt.Tooltip("Date:N"), alt.Tooltip("opponent:N", title="Opponent"),
                 alt.Tooltip("scanned_fans:Q", title="Fans in seats", format=",.0f")])
    this_x = float(chart_df.loc[chart_df.kind == "This game: forecast", "x"].iloc[0])
    band = alt.Chart(pd.DataFrame([{"x": this_x, "lo": p["fans_low"], "hi": p["fans_high"]}])).mark_rule(
        strokeWidth=4, color="#d1495b", opacity=0.45).encode(
        x=x_enc, y=alt.Y("lo:Q", scale=alt.Scale(zero=False), axis=y_axis), y2="hi:Q",
        tooltip=[alt.Tooltip("lo:Q", title="Likely low", format=",.0f"), alt.Tooltip("hi:Q", title="Likely high", format=",.0f")])
    st.altair_chart((band + pts).properties(height=380, padding={"left": 10, "right": 10, "top": 5, "bottom": 5}),
                    width="stretch")
    st.caption("Each dot is one home game; the red bar is this game's likely range. 2020 is left out (COVID seating limits). "
               "SMU joined the ACC in 2024; crowds have been bigger since.")

    st.subheader("Is the forecast better than the old way?")
    if p.get("backtest_fans_mae_model"):
        st.write(f"On the two seasons before this game, each predicted using only earlier games, the forecast missed fans in "
                 f"seats by **{p['backtest_fans_mae_model']:,.0f}** on average, against **{p['backtest_fans_mae_baseline']:,.0f}** "
                 f"for last season's average for similar games.")
    data_footer(p)


def page_food():
    data = pick_game()
    p, food = data["plan"], data["food"]
    sname, _, iname, icat = names()
    st.title(f"Food order: {p['opponent']}, {nice_date(p['game_date'])}")
    c1, c2, c3 = st.columns(3)
    c1.metric("Items to order", f"{food.order_units.sum():,.0f}")
    c2.metric("Expected sales", f"${food.expected_revenue.sum():,.0f}")
    c3.metric("Expected food thrown out", f"${food.expected_waste_cost.sum():,.0f}",
              help="Hot food, BBQ and tacos left over. Drinks, snacks and beer go back to stock.")

    st.subheader("Order by item")
    by_item = food.groupby("item_id").agg(order=("order_units", "sum"), demand=("expected_demand", "sum")).reset_index()
    by_item["Item"] = by_item.item_id.map(iname)
    long = by_item.melt(id_vars="Item", value_vars=["demand", "order"], var_name="what", value_name="units")
    long["what"] = long.what.map({"demand": "Expected to sell", "order": "Order"})
    st.altair_chart(alt.Chart(long).mark_bar().encode(
        y=alt.Y("Item:N", sort="-x", title=None, axis=alt.Axis(labelLimit=220)), x=alt.X("units:Q", title="Units"),
        yOffset="what:N", color=alt.Color("what:N", title=None, legend=alt.Legend(orient="top"),
                                         scale=alt.Scale(range=["#8a94a6", "#2a6f97"])),
        tooltip=["Item", "what", alt.Tooltip("units:Q", format=",")]), width="stretch")
    st.caption("Order is above expected sales on purpose: hot food is ordered so that about 7 in 10 stands do not run out; "
               "drinks, snacks and beer keep, so they are ordered so that 19 in 20 do not run out.")

    st.subheader("Order sheet by stand")
    sheet = food.assign(Stand=food.stand_id.map(sname), Item=food.item_id.map(iname)).pivot_table(
        index="Item", columns="Stand", values="order_units", aggfunc="sum")
    sheet = sheet.apply(lambda col: col.map(lambda v: "—" if pd.isna(v) else f"{int(v):,}"))
    st.dataframe(sheet, width="stretch")
    st.caption("— means the stand does not sell that item.")

    st.subheader("Most likely to sell out")
    risk = food.sort_values("chance_sell_out", ascending=False).head(6)
    st.dataframe(pd.DataFrame({"Stand": risk.stand_id.map(sname), "Item": risk.item_id.map(iname),
                               "Order": risk.order_units, "Expected to sell": risk.expected_demand,
                               "Chance of selling out": (risk.chance_sell_out * 100).round(0).astype(int).astype(str) + "%"}),
                 hide_index=True, width="stretch")
    data_footer(p)


def page_staff():
    data = pick_game()
    p, staff = data["plan"], data["staff"]
    sname, sloc, _, _ = names()
    st.title(f"Stand staffing: {p['opponent']}, {nice_date(p['game_date'])}")
    c1, c2, c3 = st.columns(3)
    c1.metric("Workers", f"{staff.workers.sum():,.0f}")
    c2.metric("Labor cost", f"${staff.labor_cost.sum():,.0f}")
    c3.metric("Labor per fan", f"${staff.labor_cost.sum() / p['fans_forecast']:.2f}")
    st.subheader("Expected line at the busiest time")
    d = staff.assign(Stand=staff.stand_id.map(sname))
    bars = alt.Chart(d).mark_bar(color="#2a6f97").encode(
        y=alt.Y("Stand:N", sort="-x", title=None, axis=alt.Axis(labelLimit=220)), x=alt.X("expected_peak_wait_min:Q", title="Minutes"),
        tooltip=["Stand", alt.Tooltip("workers:Q", title="Workers"), alt.Tooltip("expected_peak_wait_min:Q", title="Busiest line (min)")])
    rule = alt.Chart(pd.DataFrame({"t": [TARGET]})).mark_rule(color="#d1495b", strokeDash=[4, 4]).encode(x="t:Q")
    st.altair_chart(bars + rule, width="stretch")
    st.caption(f"Dashed line: the {TARGET}-minute target.")
    st.dataframe(pd.DataFrame({"Stand": d.Stand, "Where": d.stand_id.map(sloc), "Workers": d.workers,
                               "Expected customers": d.expected_transactions,
                               "Busiest line (min)": d.expected_peak_wait_min, "Average line (min)": d.expected_avg_wait_min,
                               "Labor cost": d.labor_cost.map("${:,.0f}".format)}), hide_index=True, width="stretch")
    st.caption(f"Shifts are {staff.shift_hours.iloc[0]:g} hours at ${staff.hourly_wage.iloc[0]:.2f}/hour.")
    data_footer(p)


def page_approve():
    from approve_plan import decide
    st.title("Approve a plan")
    if CLOUD:
        st.write("Nothing is final until the manager approves it. Agents cannot approve plans.")
        st.info("This online copy is view-only. The manager approves on the planning laptop (in Claude Code or the "
                "local dashboard); after a person says yes, `scripts/sync_to_cloud.py` copies the decision here.")
        pend = []
    else:
        st.write("Nothing is final until you approve it here or in Claude Code. Agents cannot approve plans.")
        pend = pending_runs()
    if not pend:
        st.info("No plans are waiting for approval.")
    for d, s in pend:
        data = plan_from_run(d, s)
        p, food, staff = data["plan"], data["food"], data["staff"]
        with st.container(border=True):
            st.subheader(f"{p['opponent']} · {nice_date(p['game_date'])}")
            st.write(f"**{p['fans_forecast']:,.0f}** fans expected · **{food.order_units.sum():,.0f}** items (about "
                     f"${food.order_cost.sum():,.0f}) · **{staff.workers.sum():,.0f}** workers (${staff.labor_cost.sum():,.0f}) · "
                     f"longest line {staff.expected_peak_wait_min.max():.1f} min · checker: {plain(p['checker_verdict'])} after "
                     f"{p['checker_rounds']} round(s)")
            checker_notes(data)
            who = st.text_input("Your name", key=f"who_{d.name}")
            note = st.text_input("Note (required to reject, or to approve a flagged plan)", key=f"note_{d.name}")
            a, r = st.columns(2)
            for col, approve, label in ((a, True, "Approve"), (r, False, "Reject")):
                if col.button(label, key=f"{label}_{d.name}", type="primary" if approve else "secondary"):
                    try:
                        st.success(decide(d, approve, who, note))
                        st.cache_data.clear()
                    except SystemExit as e:
                        st.warning(str(e))
    st.subheader("Decisions so far")
    dec = q("SELECT game_date, opponent, decision, decided_by, decided_at, note FROM plans ORDER BY decided_at DESC")
    if len(dec):
        st.dataframe(dec.rename(columns={"game_date": "Game", "opponent": "Opponent", "decision": "Decision",
                                         "decided_by": "By", "decided_at": "When", "note": "Note"}), hide_index=True, width="stretch")


def page_results():
    st.title("How did the plans do?")
    sc = q("SELECT * FROM plan_scores ORDER BY game_date")
    if sc.empty:
        st.info("No scored games yet. After a plan is approved, run `python generator/score_plan.py work/runs/<run id>`.")
        return
    st.write("Each plan is replayed against what really happened at that game, next to the order and staffing "
             "the old spreadsheet way produced for the same game.")
    rows = [("Food thrown out ($)", "waste_cost", "${:,.0f}"), ("Stand-items that sold out", "sellouts", "{:,.0f}"),
            ("Sales lost to sellouts ($)", "lost_sales_revenue", "${:,.0f}"), ("Average line (min)", "avg_wait_min", "{:.1f}"),
            ("Stands with a line over 10 min", "stands_over_wait_target", "{:,.0f}"), ("Labor per fan ($)", "labor_cost_per_fan", "${:.2f}"),
            ("Revenue minus food, waste and labor ($)", "net_after_food_waste_labor", "${:,.0f}")]
    for g in sc.itertuples():
        with st.container(border=True):
            st.subheader(f"{g.opponent} · {nice_date(g.game_date)}")
            st.write(f"Fans in seats: forecast **{g.fans_forecast:,.0f}**, actual **{g.fans_actual:,.0f}** "
                     f"({'inside' if g.fans_in_80pct_range else 'outside'} the forecast range).")
            st.dataframe(pd.DataFrame([{"Measure": lab, "This plan": fmt.format(getattr(g, f"ours_{k}")),
                                        "Old way": fmt.format(getattr(g, f"old_{k}"))} for lab, k, fmt in rows]),
                         hide_index=True, width="stretch")
    st.caption("“Actual” comes from the project's generated game-day data, which the planning agents never see.")


# GDP_START_PAGE lets the automated tests open one page directly (work/tests/test_dashboard.py).
START = __import__("os").environ.get("GDP_START_PAGE", "plan")
PAGES = [(page_plan, "This game's plan", "🏈", "plan"), (page_forecast, "Crowd forecast", "👥", "forecast"),
         (page_food, "Food order", "🌭", "food"), (page_staff, "Staffing", "🧑‍🍳", "staff"),
         (page_approve, "Approve a plan", "✅", "approve"), (page_results, "How did it do?", "📊", "results")]
nav = st.navigation([st.Page(f, title=t, icon=i, url_path=u, default=(u == START)) for f, t, i, u in PAGES])
st.sidebar.markdown("**How to use this**\n1. Pick the game at the top of the page.\n"
                    "2. Start on *This game's plan* for the totals.\n"
                    "3. *Food order* and *Staffing* give the detail by stand.")
st.sidebar.caption("SMU Hospitality · Gerald J. Ford Stadium")
st.sidebar.caption("Data: class cloud database" if CLOUD else "Data: local database")
nav.run()
