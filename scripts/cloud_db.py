"""Connection to the class MySQL database (cloud bonus).

The five values (DB_HOST, DB_PORT, DB_USER, DB_PASSWORD, DB_NAME) come from .env for scripts and from
.streamlit/secrets.toml for the dashboard. Both files are in .gitignore. The password is never printed.

Usage:  python scripts/cloud_db.py      -> checks the login with SELECT USER(), DATABASE();
"""
import os
import sys

KEYS = ("DB_HOST", "DB_PORT", "DB_USER", "DB_PASSWORD", "DB_NAME")


def settings_from_env():
    """The five values from .env (via os.environ)."""
    from common import load_env
    load_env()
    return {k: os.environ.get(k, "").strip() for k in KEYS}


def missing(cfg):
    return [k for k in KEYS if not str(cfg.get(k, "")).strip()]


def make_engine(cfg):
    """A small SQLAlchemy engine: at most 2 connections, because the class server is shared."""
    from sqlalchemy import create_engine
    from sqlalchemy.engine import URL
    url = URL.create("mysql+pymysql", username=cfg["DB_USER"], password=cfg["DB_PASSWORD"], host=cfg["DB_HOST"],
                     port=int(cfg["DB_PORT"]), database=cfg["DB_NAME"])
    return create_engine(url, pool_size=1, max_overflow=1, pool_pre_ping=True, pool_recycle=280)


def main():
    cfg = settings_from_env()
    if missing(cfg):
        sys.exit(f"STOP: fill in {', '.join(missing(cfg))} in .env first.")
    from sqlalchemy import text
    engine = make_engine(cfg)
    try:
        with engine.connect() as con:
            user, db = con.execute(text("SELECT USER(), DATABASE()")).one()
            tables = [r[0] for r in con.execute(text("SHOW TABLES"))]
        print(f"OK: connected as {user}, database {db}. Tables there now: {len(tables)} {tables if tables else ''}")
    except Exception as e:  # noqa: BLE001 - show the reason without the password
        sys.exit(f"STOP: could not connect: {type(e).__name__}: {str(e).splitlines()[0][:200]}")
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
