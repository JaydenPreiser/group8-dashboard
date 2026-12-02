"""Shared code for the /plan-game scripts: run folders, the run log, history cut-off, features, ridge model."""
import json
import math
import sqlite3
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd

from common import DB_PATH, ROOT, stop

CONFIG = json.loads((ROOT / "planning_config.json").read_text(encoding="utf-8"))
RUNS = ROOT / "work" / "runs"


# ------------------------------------------------------------------ run folder and log
def run_dir_arg(path_str):
    run = Path(path_str)
    run = run if run.is_absolute() else ROOT / run
    if not (run / "run.json").exists():
        stop(f"{path_str} is not a run folder (no run.json). Start with scripts/plan_prepare.py.")
    return run


def load_run(run):
    return json.loads((run / "run.json").read_text(encoding="utf-8"))


def save_run(run, state):
    (run / "run.json").write_text(json.dumps(state, indent=2, default=str), encoding="utf-8")


def log_step(run, step, text):
    """Append a timestamped step to the run's log.md (CLAUDE.md rule 5)."""
    stamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with open(run / "log.md", "a", encoding="utf-8") as fh:
        fh.write(f"\n### {stamp} | {step}\n\n{text.strip()}\n")


def write_json(run, name, obj):
    (run / name).write_text(json.dumps(obj, indent=2, default=_jsonable), encoding="utf-8")


def _jsonable(o):
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, (np.floating,)):
        return float(o)
    if isinstance(o, (np.bool_,)):
        return bool(o)
    return str(o)


# ------------------------------------------------------------------ history (cut-off enforced here)
def history(cutoff_date):
    """Every table the planners may use, limited to games strictly BEFORE cutoff_date.
    This is the only way the planning scripts read the database, so a held-out game's results never leak in."""
    with sqlite3.connect(DB_PATH) as con:
        games = pd.read_sql("SELECT * FROM games WHERE game_date < ? AND use_for_training = 1", con, params=[cutoff_date])
        ids = tuple(games.game_id) or (-1,)
        q = f"IN ({','.join('?' * len(ids))})"
        sales = pd.read_sql(f"SELECT * FROM sales WHERE game_id {q}", con, params=ids)
        staffing = pd.read_sql(f"SELECT * FROM staffing WHERE game_id {q}", con, params=ids)
        scans = pd.read_sql(f"SELECT * FROM gate_scans WHERE game_id {q}", con, params=ids)
        stands = pd.read_sql("SELECT * FROM stands", con)
        menu = pd.read_sql("SELECT * FROM menu", con)
        stand_menu = pd.read_sql("SELECT * FROM stand_menu", con)
    con.close()
    if len(games) < 20:
        stop(f"only {len(games)} usable games before {cutoff_date}; need at least 20 to plan.")
    games = games.merge(scans[["game_id", "scanned_fans"]], on="game_id", how="left")
    return {"games": games, "sales": sales, "staffing": staffing, "stands": stands,
            "menu": menu, "stand_menu": stand_menu}


# ------------------------------------------------------------------ features
GAME_FEATURES = ["acc", "fcs", "conference", "rival", "early", "night", "heat", "cold", "rain"]


def features_from_games(games):
    """Features for past games (actual weather)."""
    return pd.DataFrame({
        "acc": games.acc_era.astype(float),
        "fcs": (games.opponent_division == "FCS").astype(float),
        "conference": games.conference_game.astype(float),
        "rival": games.opponent.isin(CONFIG["rivals"]).astype(float),
        "early": (games.kickoff_hour < 13).astype(float),
        "night": (games.kickoff_hour >= 18).astype(float),
        "heat": ((games.feels_like_f_max - 80).clip(lower=0) / 10),
        "cold": ((60 - games.feels_like_f_max).clip(lower=0) / 10),
        "rain": (games.rain_in_game >= 0.05).astype(float),
    }, index=games.index)


def features_from_week(week):
    """Features for the game being planned (forecast weather)."""
    hour = int(week["kickoff_local"][:2]) + int(week["kickoff_local"][3:5]) / 60
    feels = float(week["forecast_feels_like_max_f"])
    return pd.DataFrame([{
        "acc": float(week["acc_season"]),
        "fcs": float(week["opponent_division"] == "FCS"),
        "conference": float(week["conference_game"]),
        "rival": float(week["opponent"] in CONFIG["rivals"]),
        "early": float(hour < 13),
        "night": float(hour >= 18),
        "heat": max(0.0, feels - 80) / 10,
        "cold": max(0.0, 60 - feels) / 10,
        "rain": float(int(week["forecast_rain_chance_pct"]) >= 50),
    }])


# ------------------------------------------------------------------ ridge regression (small data, stable)
class Ridge:
    def __init__(self, lam=None):
        self.lam = CONFIG["ridge_lambda"] if lam is None else lam

    def fit(self, X, y):
        X = np.asarray(X, float)
        self.mu, self.sd = X.mean(0), X.std(0)
        self.sd[self.sd == 0] = 1.0
        Z = (X - self.mu) / self.sd
        A = np.c_[np.ones(len(Z)), Z]
        pen = np.eye(A.shape[1]) * self.lam
        pen[0, 0] = 0.0                                # do not shrink the intercept
        self.beta = np.linalg.solve(A.T @ A + pen, A.T @ np.asarray(y, float))
        self.resid_sd = float(np.std(np.asarray(y, float) - self.predict(X), ddof=1))
        return self

    def predict(self, X):
        Z = (np.asarray(X, float) - self.mu) / self.sd
        return np.c_[np.ones(len(Z)), Z] @ self.beta

    def effects(self, names):
        """Effect of each feature in original units (change in y for +1 of the feature)."""
        return {n: round(float(b / s), 4) for n, b, s in zip(names, self.beta[1:], self.sd)}


# ------------------------------------------------------------------ normal distribution helpers
def norm_cdf(z):
    return 0.5 * (1 + math.erf(z / math.sqrt(2)))


def norm_pdf(z):
    return math.exp(-z * z / 2) / math.sqrt(2 * math.pi)


def norm_ppf(p):
    """Inverse normal CDF (bisection; accurate enough for service levels)."""
    lo, hi = -6.0, 6.0
    for _ in range(80):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if norm_cdf(mid) < p else (lo, mid)
    return (lo + hi) / 2


def parse_adjustments(items, allowed_keys, label):
    """Parse KEY=factor:reason adjustments given by an agent; every one needs a reason and stays in range."""
    out = {}
    for raw in items or []:
        if "=" not in raw or ":" not in raw:
            stop(f"{label} adjustment {raw!r} must look like KEY=1.10:reason")
        key, rest = raw.split("=", 1)
        factor_s, reason = rest.split(":", 1)
        key = key.strip().upper()
        if key not in allowed_keys:
            stop(f"{label} adjustment key {key!r} is not one of {sorted(allowed_keys)}")
        factor = float(factor_s)
        if not CONFIG["min_adjust_factor"] <= factor <= CONFIG["max_adjust_factor"]:
            stop(f"{label} adjustment {key}={factor} is outside {CONFIG['min_adjust_factor']}-{CONFIG['max_adjust_factor']} "
                 f"(planning_config.json). A bigger change needs the manager, not an agent.")
        if len(reason.strip()) < 10:
            stop(f"{label} adjustment {key} needs a real reason (10+ characters).")
        out[key] = {"factor": factor, "reason": reason.strip()}
    return out
