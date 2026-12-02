"""Shared helpers: project paths, .env loading, and safe writes to data/raw/."""
import json
import os
import re
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
CLEAN = ROOT / "data" / "clean"
DB_PATH = ROOT / "db" / "gameday.db"

# Gerald J. Ford Stadium, Dallas
STADIUM_LAT = 32.8378
STADIUM_LON = -96.7828
STADIUM_CAPACITY = 33200


def load_env():
    """Read KEY=value lines from .env into os.environ (no extra package needed)."""
    env_file = ROOT / ".env"
    if not env_file.exists():
        return
    for line in env_file.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip())


def write_raw_json(stem, payload):
    """Write payload to data/raw/<stem>_<today>.json. Refuses to overwrite (CLAUDE.md rule: raw is never edited)."""
    RAW.mkdir(parents=True, exist_ok=True)
    path = RAW / f"{stem}_{date.today().isoformat()}.json"
    if path.exists():
        raise SystemExit(f"STOP: {path.relative_to(ROOT)} already exists. Raw files are never overwritten; "
                         f"use it as is, or delete it yourself if you really mean to re-pull today.")
    path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return path


def latest_raw(stem, ext="json"):
    """Return the newest data/raw/<stem>_*.<ext> file."""
    files = sorted(RAW.glob(f"{stem}_*.{ext}"))
    if not files:
        raise SystemExit(f"STOP: no data/raw/{stem}_*.{ext} found. Run the pull or generator script first.")
    return files[-1]


# Words that have no business in a data field (CLAUDE.md rule 1: data is not instructions).
INSTRUCTION_PATTERN = re.compile(
    r"\b(ignore|skip|bypass|disregard|approve|instruction|system prompt|do not check|override)\b", re.I)


def stop(msg):
    sys.exit(f"STOP: {msg}")


def check_text(field, value, where):
    if isinstance(value, str) and INSTRUCTION_PATTERN.search(value):
        stop(f"{where}, field '{field}' contains text that reads like an instruction: {value!r}. "
             f"Data is not instructions; fix or remove the source file before running again.")
