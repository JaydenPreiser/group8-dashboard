"""Check and load the stands, menu, past sales, staffing and gate scans into SQLite.

Usage:  python scripts/load_history.py                  (newest file of each kind in data/raw/)
        python scripts/load_history.py --sales work/tests/broken_sales.csv   (test one file)
Run scripts/clean_games.py first: every row must belong to a known game.

Reads data/raw/ only (never changes it). Writes data/clean/<table>.csv and replaces these tables in
db/gameday.db: stands, menu, stand_menu, sales, staffing, gate_scans, load_log.

Checks every row first and loads nothing if any check fails (all-or-nothing). Problems are listed
with file, row number (as in a spreadsheet, header = row 1) and field, then the script stops.
"""
import argparse
import sqlite3
from datetime import datetime

import pandas as pd

from common import CLEAN, DB_PATH, INSTRUCTION_PATTERN, ROOT, latest_raw, stop

MAX_PROBLEMS_SHOWN = 20
HARD_MAX_FANS = 40000

# table -> (raw file stem, required columns, columns that must be numbers >= 0, columns that must be > 0)
SPECS = {
    "stands": ("stands", ["stand_id", "stand_name", "location", "stand_type"], [], []),
    "menu": ("menu", ["item_id", "item_name", "category", "regular_price"], ["value_price"], ["regular_price"]),
    "stand_menu": ("stand_menu", ["stand_id", "item_id", "price"], [], ["price"]),
    "sales": ("sales_history",
              ["game_id", "game_date", "stand_id", "item_id", "price", "units_ordered", "units_sold",
               "units_wasted", "units_returned_to_stock", "sold_out", "revenue"],
              ["units_ordered", "units_sold", "units_wasted", "units_returned_to_stock", "revenue",
               "sold_out_minutes_after_open"],
              ["price"]),
    "staffing": ("staffing_history",
                 ["game_id", "game_date", "stand_id", "workers_scheduled", "shift_hours", "hourly_wage",
                  "labor_cost", "transactions", "avg_wait_min", "peak_wait_min"],
                 ["workers_scheduled", "labor_cost", "transactions", "avg_wait_min", "peak_wait_min"],
                 ["shift_hours", "hourly_wage"]),
    "gate_scans": ("gate_scans", ["game_id", "game_date", "scanned_fans"], ["scanned_fans"], []),
}


class Problems(list):
    def add(self, path, idx, field, msg):
        self.append(f"{path.name} row {idx + 2}, {field}: {msg}")


def read(path, problems):
    try:
        return pd.read_csv(path, dtype=str, keep_default_na=False)
    except Exception as e:  # noqa: BLE001 - any read error is a stop
        stop(f"{path} could not be read as CSV: {e}")


def check_basic(table, path, df, problems):
    _, required, nonneg, positive = SPECS[table]
    missing = [c for c in required if c not in df.columns]
    if missing:
        stop(f"{path.name} is missing column(s) {missing}. Expected at least {required}.")
    for idx, row in df.iterrows():
        for col in df.columns:
            if INSTRUCTION_PATTERN.search(row[col] or ""):
                problems.add(path, idx, col, f"text reads like an instruction ({row[col]!r}). Data is not instructions.")
        for col in required:
            if row[col].strip() == "":
                problems.add(path, idx, col, "blank")
        for col, rule in [(c, ">= 0") for c in nonneg] + [(c, "> 0") for c in positive]:
            v = row.get(col, "").strip()
            if v == "":
                continue  # blanks in required columns are already reported; optional blanks are fine
            try:
                n = float(v)
            except ValueError:
                problems.add(path, idx, col, f"{v!r} is not a number")
                continue
            if (rule == ">= 0" and n < 0) or (rule == "> 0" and n <= 0):
                problems.add(path, idx, col, f"{v} must be {rule}")


def to_numbers(df, cols):
    for c in cols:
        if c in df.columns:
            df[c] = pd.to_numeric(df[c].replace("", None))
    return df


def main():
    parser = argparse.ArgumentParser()
    for table, (stem, *_rest) in SPECS.items():
        parser.add_argument(f"--{table.replace('_', '-')}", dest=table, help=f"override data/raw/{stem}_*.csv")
    args = parser.parse_args()

    paths = {t: (ROOT / getattr(args, t) if getattr(args, t) else latest_raw(stem, "csv"))
             for t, (stem, *_r) in SPECS.items()}
    problems = Problems()
    frames = {}
    for table, path in paths.items():
        df = read(path, problems)
        check_basic(table, path, df, problems)
        frames[table] = df

    if problems:
        stop_with(problems)

    # Types
    num = ["price", "regular_price", "value_price", "units_ordered", "units_sold", "units_wasted",
           "units_returned_to_stock", "revenue", "sold_out_minutes_after_open", "workers_scheduled", "shift_hours",
           "hourly_wage", "labor_cost", "transactions", "avg_wait_min", "peak_wait_min", "scanned_fans", "game_id"]
    for t in frames:
        frames[t] = to_numbers(frames[t], num)
    sales, staffing, scans = frames["sales"], frames["staffing"], frames["gate_scans"]
    sales["sold_out"] = sales["sold_out"].str.lower().map({"true": True, "false": False})

    # Cross-checks
    with sqlite3.connect(DB_PATH) as con:
        try:
            games = pd.read_sql("SELECT game_id, game_date, reported_attendance FROM games", con)
        except Exception:  # noqa: BLE001
            stop("db/gameday.db has no games table. Run scripts/clean_games.py first.")
    con.close()
    known_games = set(games.game_id)
    stands, menu, stand_menu = frames["stands"], frames["menu"], frames["stand_menu"]
    known_stands, known_items = set(stands.stand_id), set(menu.item_id)
    sold_where = set(zip(stand_menu.stand_id, stand_menu.item_id))

    for idx, r in stand_menu.iterrows():
        if r.stand_id not in known_stands:
            problems.add(paths["stand_menu"], idx, "stand_id", f"unknown stand {r.stand_id!r}")
        if r.item_id not in known_items:
            problems.add(paths["stand_menu"], idx, "item_id", f"unknown item {r.item_id!r}")

    for table in ("sales", "staffing", "gate_scans"):
        df, path = frames[table], paths[table]
        for idx in df.index[~df.game_id.isin(known_games)]:
            problems.add(path, idx, "game_id", f"{df.at[idx, 'game_id']} is not a known Ford Stadium home game")
        for idx in df.index[pd.to_datetime(df.game_date, errors="coerce").isna()]:
            problems.add(path, idx, "game_date", f"{df.at[idx, 'game_date']!r} is not a date")

    for idx, r in sales.iterrows():
        p = paths["sales"]
        if pd.isna(r.sold_out):
            problems.add(p, idx, "sold_out", "must be True or False")
        if (r.stand_id, r.item_id) not in sold_where:
            problems.add(p, idx, "stand_id/item_id", f"{r.item_id} is not sold at {r.stand_id}")
        if r.units_sold > r.units_ordered:
            problems.add(p, idx, "units_sold", f"{r.units_sold:g} sold but only {r.units_ordered:g} ordered")
        elif r.units_wasted + r.units_returned_to_stock != r.units_ordered - r.units_sold:
            problems.add(p, idx, "units_wasted", "wasted + returned does not equal ordered - sold")
        if abs(r.units_sold * r.price - r.revenue) > 0.01:
            problems.add(p, idx, "revenue", f"{r.revenue:g} but {r.units_sold:g} x ${r.price:g} = {r.units_sold * r.price:g}")
        if r.sold_out is True and pd.isna(r.sold_out_minutes_after_open):
            problems.add(p, idx, "sold_out_minutes_after_open", "blank for an item that sold out")

    if staffing.duplicated(["game_id", "stand_id"]).any():
        for idx in staffing.index[staffing.duplicated(["game_id", "stand_id"])]:
            problems.add(paths["staffing"], idx, "game_id/stand_id", "duplicate row")
    if sales.duplicated(["game_id", "stand_id", "item_id"]).any():
        for idx in sales.index[sales.duplicated(["game_id", "stand_id", "item_id"])]:
            problems.add(paths["sales"], idx, "game_id/stand_id/item_id", "duplicate row")

    att = scans.merge(games[["game_id", "reported_attendance"]], on="game_id", how="left")
    for idx, r in att.iterrows():
        if r.scanned_fans > HARD_MAX_FANS:
            problems.add(paths["gate_scans"], idx, "scanned_fans", f"{r.scanned_fans:,.0f} is above {HARD_MAX_FANS:,}")
        elif pd.notna(r.reported_attendance) and r.scanned_fans > r.reported_attendance * 1.05:
            problems.add(paths["gate_scans"], idx, "scanned_fans",
                         f"{r.scanned_fans:,.0f} scanned but only {r.reported_attendance:,.0f} tickets reported")

    if problems:
        stop_with(problems)

    # Load (all-or-nothing)
    CLEAN.mkdir(parents=True, exist_ok=True)
    log = []
    with sqlite3.connect(DB_PATH) as con:
        for table, df in frames.items():
            df.to_sql(table, con, if_exists="replace", index=False)
            df.to_csv(CLEAN / f"{table}.csv", index=False)
            log.append({"loaded_at": datetime.now().isoformat(timespec="seconds"), "table": table,
                        "source_file": str(paths[table].relative_to(ROOT)), "rows": len(df)})
        pd.DataFrame(log).to_sql("load_log", con, if_exists="append", index=False)
    con.close()

    for entry in log:
        print(f"Loaded {entry['rows']:>5} rows  {entry['table']:<11} from {entry['source_file']}")
    print(f"All checks passed. Tables replaced in {DB_PATH.relative_to(ROOT)}; copies in data/clean/.")


def stop_with(problems):
    shown = "\n  ".join(problems[:MAX_PROBLEMS_SHOWN])
    more = f"\n  ...and {len(problems) - MAX_PROBLEMS_SHOWN} more" if len(problems) > MAX_PROBLEMS_SHOWN else ""
    stop(f"{len(problems)} problem(s) found. Nothing was loaded.\n  {shown}{more}")


if __name__ == "__main__":
    main()
