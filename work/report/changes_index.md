# Changes Index: Group 8 Game-Day Planner

*Built from `decisions.md` on 2026-12-01. It shows where each change is recorded, so you can find the evidence quickly.*

> **This is not synthesis text.** The assignment says the synthesis must be written by the team, with "no AI writing or rewriting." Use this index only to find where things are recorded. Then go to the source file and write about it in your own words.

## 1. Changes from the proposal

| # | Proposal said | What changed | Where to look |
|---|---|---|---|
| D2 | Use a show rate | Show rate learned per game from gate scans, not a fixed number. ETAMU 77.3%, Miami 80.5% | `02_forecast.json`, `work/how_the_numbers_work.md` |
| D3 | Hide the sales formula | `generator/` off-limits; `score_plan.py` refuses to score before a decision | `.claude/agents/*.md`, `generator/score_plan.py` lines 71–72 |
| D4 | 4 agents, 3-round cap | ETAMU took 1 round; Miami used all 3, with conflict R2 left open at the cap | Miami `log.md` 17:01–17:07, `05_check_round1-3_review.md` |
| D17 | Staff cost per fan goes down | **Goal not met.** Labor per fan about doubled; net about even; lines 4 min vs 16 min | `work/tests/dev_runs/`, D17 table |

## 2. Data decisions

| # | Change | Date / who | Where to look |
|---|---|---|---|
| D7 | Raw files dated; scripts refuse to overwrite | 12-01, Jayden | `scripts/pull_games.py`, `pull_weather.py` |
| D8 | Rule 2 changed: flag 33,200–40,000, stop only above 40,000 (7 real games over capacity, max 35,569) | 12-01, Jayden | `data/raw/cfbd_games_2026-12-01.json` |
| D9 | 2020 COVID games excluded; 2023 duplicate 21,490 verified real; neutral-site games excluded | 12-01, both | `scripts/clean_games.py` |
| D10 | Menu and stands: SMU sources first, estimates marked in a `basis` column | 12-01, both | `data/raw/menu_…csv`, `stands_…csv` |
| D11 | First generated history broken (39 of 53 items sold out every game), so the generator was fixed | 12-01 | `generator/generate_history.py` |
| D12 | Test on held-out 2025 games (ETAMU, Miami) instead of 2026 | 12-01, both | D12 |
| D13 | Game-week weather = actual + random error | 12-01, both | game-week CSVs, `generator/hidden_assumptions.md` §1 |
| D14 | Miami marked Homecoming; the model cannot measure it | 12-01, both | Miami game-week file |

## 3. Planning method

| # | Change | Where to look |
|---|---|---|
| D15 | Ridge regression forecast (error 3,238 / 3,509 fans vs 6,569 / 6,982 for the baseline) | `scripts/forecast.py` |
| D15 | Newsvendor rule for food: about 30% sellout chance accepted on hot food | `scripts/food_plan.py`, `planning_config.json` |
| D15 | Agent adjustments limited to ×0.67–×1.5, each with a written reason | `planning_config.json` |
| D16 | Scoring against the old manager; dashboard layout | `generator/score_plan.py`, `app/app.py` |

## 4. Times we overruled or caught an agent

| What | Caught by | Where to look |
|---|---|---|
| Homecoming buffer: manager overruled the forecast agent (+17 workers, then +10% food). Actual crowd +5.5%; net about $5,200 lower | Checker W1/W2, Jayden | D18, Miami `log.md` 17:04/17:06, `07_score.md` |
| Staff agent notes said 275 workers; CSV had 292 | Checker round 2 (R1) | `05_check_round2_review.md` |
| Food agent notes said 16 risky items; CSV had 15 | Checker round 3 (R2), left open | `05_check_round3_review.md`, `log.md` 17:09 |
| Main session added up the buffer wrong (+14 vs the real +17) | Script output | D18 |
| Forecast agent used 2 of 11 backtest games | Checker W1 | `02_forecast_notes.md` |
| Dashboard hid the checker's conflicts | Chrome DevTools MCP test | D19, `work/tests/dashboard_test_2026-12-01.md`, `work/screenshots/design_changes/` |
| Hidden assumptions were in a file agents could open | Claude, while writing D3 | D20, `generator/hidden_assumptions.md` |

## 5. Dashboard fixes (D19)

Checker conflicts and warnings now shown · chart axes fixed · "9.8 min" instead of "10 min" · "—" instead of 0 for items a stand doesn't sell · plain words instead of codes · long names no longer cut off.
Before/after screenshots: `work/screenshots/design_changes/`. Tests: `work/tests/test_dashboard.py` (6 pages OK).

## 6. Still open

Nothing. D11 and D16 reviewed and agreed by Rinor & Jayden (2026-12-02); the D9 "TBD" line, the overrule draft note and the [confirm] items removed; D21 records that we worked together on the same laptop.
