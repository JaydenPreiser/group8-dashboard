"""Change the class database's starting password (Cloud Bonus Guide, Stage 2), without the password passing
through the chat.

1. In .env put the starting password in DB_PASSWORD and your new one in DB_NEW_PASSWORD
   (no quotes or backslashes in it).
2. python scripts/db_change_password.py
3. Then move the new password into DB_PASSWORD in .env and in .streamlit/secrets.toml, and empty DB_NEW_PASSWORD.
"""
import sys

import pymysql

from cloud_db import missing, settings_from_env


def main():
    cfg = settings_from_env()
    import os
    new = os.environ.get("DB_NEW_PASSWORD", "").strip()
    if missing(cfg):
        sys.exit(f"STOP: fill in {', '.join(missing(cfg))} in .env first.")
    if not new:
        sys.exit("STOP: put your new password in DB_NEW_PASSWORD in .env.")
    if any(c in new for c in "'\"\\"):
        sys.exit("STOP: the new password must not contain quotes or backslashes (Cloud Bonus Guide).")
    if new == cfg["DB_PASSWORD"]:
        sys.exit("STOP: DB_NEW_PASSWORD is the same as DB_PASSWORD. Nothing to change.")
    args = dict(host=cfg["DB_HOST"], port=int(cfg["DB_PORT"]), user=cfg["DB_USER"], database=cfg["DB_NAME"])
    try:
        con = pymysql.connect(password=cfg["DB_PASSWORD"], **args)
    except pymysql.MySQLError as e:
        sys.exit(f"STOP: could not log in with DB_PASSWORD: {e.args[-1] if e.args else e}")
    try:
        with con.cursor() as cur:
            cur.execute("ALTER USER USER() IDENTIFIED BY %s", (new,))
    finally:
        con.close()
    con = pymysql.connect(password=new, **args)  # prove the new one works
    con.close()
    print("OK: password changed and the new one works. Now put it in DB_PASSWORD in .env and "
          ".streamlit/secrets.toml, and empty DB_NEW_PASSWORD.")


if __name__ == "__main__":
    main()
