"""Open every dashboard page headlessly and report any Python errors.
Usage: python work/tests/test_dashboard.py            (local SQLite database)
       python work/tests/test_dashboard.py --cloud    (class MySQL database, using .streamlit/secrets.toml)"""
import os
import sys
from pathlib import Path
import tomllib
from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parents[2]
CLOUD = "--cloud" in sys.argv
SECRETS = tomllib.loads((ROOT / ".streamlit" / "secrets.toml").read_text(encoding="utf-8")) if CLOUD else {}
failed = 0
for page in ["plan", "forecast", "food", "staff", "approve", "results"]:
    os.environ["GDP_START_PAGE"] = page
    at = AppTest.from_file(str(ROOT / "app" / "app.py"), default_timeout=60)
    for k, v in SECRETS.items():
        at.secrets[k] = v
    at.run()
    errs = [e.value for e in at.exception]
    failed += bool(errs)
    title = at.title[0].value if at.title else "-"
    source = next((c.value for c in at.sidebar.caption if c.value.startswith("Data:")), "-")
    print(f"{page:<9} {'ERROR ' + str(errs[0])[:200] if errs else 'ok'} | {title} | {source}")
sys.exit(1 if failed else 0)
