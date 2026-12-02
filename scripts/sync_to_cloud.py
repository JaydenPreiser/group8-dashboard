"""Copy the local SQLite database (db/gameday.db) to the class MySQL database, for the cloud dashboard.

The workflow keeps writing to the local database; this script copies it to the cloud. Writing to the cloud
needs a person's yes (CLAUDE.md rule 4), so it only shows the plan unless --yes is given.

Usage:
  python scripts/sync_to_cloud.py          -> the plan: each table, rows here and in the cloud now. Writes nothing.
  python scripts/sync_to_cloud.py --yes    -> replaces each table in the cloud database with the local copy,
                                              then checks the row counts match.
Only our own database (DB_NAME in .env) is touched.
"""
import argparse
import sqlite3
import sys

import pandas as pd

from cloud_db import make_engine, missing, settings_from_env
from common import DB_PATH


def local_tables():
    with sqlite3.connect(DB_PATH) as con:
        names = [r[0] for r in con.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name")]
        return {t: pd.read_sql(f'SELECT * FROM "{t}"', con) for t in names}


def cloud_counts(engine, names):
    from sqlalchemy import inspect, text
    have = set(inspect(engine).get_table_names())
    out = {}
    with engine.connect() as con:
        for t in names:
            out[t] = con.execute(text(f"SELECT COUNT(*) FROM `{t}`")).scalar() if t in have else None
    return out


def replace_table(engine, name, df):
    """Drop and re-create one table, then load it. The class server requires a primary key on every table
    (sql_require_primary_key), so each table gets a row number `_row` as its key; the dashboard ignores it."""
    from sqlalchemy import text
    ddl = pd.io.sql.get_schema(df, name, con=engine).strip()
    head, rest = ddl.split("(", 1)
    ddl = f"{head}(`_row` BIGINT NOT NULL AUTO_INCREMENT PRIMARY KEY, {rest}"
    with engine.begin() as con:
        con.execute(text(f"DROP TABLE IF EXISTS `{name}`"))
        con.execute(text(ddl))
    df.to_sql(name, engine, if_exists="append", index=False, chunksize=500, method="multi")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--yes", action="store_true", help="a person has approved writing to the cloud database")
    a = ap.parse_args()
    cfg = settings_from_env()
    if missing(cfg):
        sys.exit(f"STOP: fill in {', '.join(missing(cfg))} in .env first.")
    if not DB_PATH.exists():
        sys.exit(f"STOP: {DB_PATH} not found. Build the local database first (README).")
    tables = local_tables()
    engine = make_engine(cfg)
    try:
        before = cloud_counts(engine, tables)
        print(f"Database {cfg['DB_NAME']} on {cfg['DB_HOST']}:")
        print(f"{'table':<16}{'local rows':>12}{'cloud now':>12}")
        for t, df in tables.items():
            print(f"{t:<16}{len(df):>12,}{'(none)' if before[t] is None else f'{before[t]:,}':>12}")
        if not a.yes:
            print("\nPLAN ONLY: nothing written. Each cloud table above will be replaced by the local copy. "
                  "Run again with --yes after a person approves.")
            return
        for t, df in tables.items():
            replace_table(engine, t, df)
        after = cloud_counts(engine, tables)
        bad = [t for t, df in tables.items() if after[t] != len(df)]
        if bad:
            sys.exit(f"STOP: row counts differ after the copy for {bad}.")
        print(f"\nOK: copied {len(tables)} tables, {sum(len(d) for d in tables.values()):,} rows; counts match.")
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
