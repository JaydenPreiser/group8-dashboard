# Run 2026-12-01_165258_2025-08-30-east-texas-a-m

Input: `data\raw\game_week_2025-08-30_east-texas-a-m.csv`

### 2026-12-01 16:52:58 | 1 input check: passed

- Game: East Texas A&M on Saturday 2025-08-30, kickoff 20:00
- Special event: none
- Forecast (made 2025-08-23): 77°F at kickoff, feels like up to 83°F, 24% rain
- History cut-off: only games before 2025-08-30 are used.

### 2026-12-01 16:53:03 | 2 forecast (scripts/forecast.py)

- History: 57 games, 2015-09-04 to 2024-11-30 (cut-off 2025-08-30)
- Reported attendance: 31,618 (baseline 30,473)
- Show rate: 77.3%  ->  fans in seats: 24,435 (80% range 19,742-29,128)
- Backtest on 13 games ([2023, 2024]): fans error 3,238 (model) vs 6,569 (baseline). Model beats baseline: True

### 2026-12-01 16:53:26 | 3 food plan (scripts/food_plan.py)

- 53 stand-items, 62,340 units, order cost $115,610
- Expected revenue $342,989 ($14.04/fan); expected waste 1,675 units ($3,833)
- Stand-items with >10% chance of selling out: 17

### 2026-12-01 16:53:59 | 4 staff plan (scripts/staff_plan.py)

- 309 workers, labor $32,136 ($1.32/fan)
- Worst expected peak wait 9.8 min (target 10); stands over target: 0

### 2026-12-01 16:54:15 | 5 checker round 1 of 3 (scripts/check_plan.py): PASS

- no findings

### 2026-12-01 16:59:14 | 6 manager decision: APPROVED

- By: Jayden
- Note: Approved as is after reviewing the ACC-effect warning; accepted the thin staffing slack at V101, BEER and TACO.
- Written to db/gameday.db tables plans, plan_food, plan_staff, plan_findings

### 2026-12-01 16:59:15 | 7 score against what happened (generator/score_plan.py)

Fans in seats: forecast 24,435, actual 26,001 (error -1,566; in 80% range: True).
Reported attendance: forecast 31,618, baseline 30,473, actual 33,044.

| Measure | Our plan | Old manager | Better |
|---|---|---|---|
| Food thrown out (units) | 1,806 | 624 | old |
| Food thrown out ($ cost) | 4,303.35 | 1,473.3 | old |
| Stand-items that sold out | 4 | 27 | ours |
| Sales lost to sellouts ($) | 846.0 | 28,165.0 | ours |
| Revenue ($) | 346,391.0 | 319,072.0 | ours |
| Workers | 309 | 154 | old |
| Labor cost ($) | 32,136.0 | 16,016.0 | old |
| Labor cost per fan ($) | 1.24 | 0.62 | old |
| Average line wait (min) | 4.3 | 16.6 | ours |
| Worst peak line wait (min) | 19.0 | 45.0 | ours |
| Stands over 10-min wait | 1 | 8 | ours |
| Revenue minus food, waste and labor ($) | 214,577.5 | 213,906.05 | ours |

### Dashboard check
Not done in this session: the chrome-devtools MCP server failed to connect at session start, so no screenshot was taken and console errors were not checked. Manager told. To redo: start `streamlit run app/app.py`, retry the MCP server, save the screenshot to `work/screenshots/2026-12-01_165258_2025-08-30-east-texas-a-m.png`.

### Summary
- Input: `data/raw/game_week_2025-08-30_east-texas-a-m.csv` (input check passed).
- Forecast: 24,435 fans in seats (80% range 19,742-29,128); 31,618 reported x 77.3% show rate; backtest MAE 3,238 vs baseline 6,569. No adjustment.
- Food: 62,340 units, cost $115,610, expected revenue $342,989, expected waste $3,833. No adjustment.
- Staff: 309 workers, $32,136 ($1.32 per fan), worst expected peak wait 9.8 min (V101). No overrides.
- Checker: 1 round, PASS, 0 conflicts; 3 warnings (ACC effect from one season; thin slack at V101/BEER/TACO; hot food ~1-in-3 sellout by design).
- Decision: APPROVED by Jayden (manager) in this conversation, after asking for and reading an explanation of the ACC-effect warning.
- Score (after decision): actual fans 26,001 (forecast -1,566, inside 80% range). Ours vs old manager: sellouts 4 vs 27; lost sales $846 vs $28,165; waste $4,303 vs $1,473; labor $32,136 vs $16,016; avg line 4.3 vs 16.6 min; net $214,578 vs $213,906. One stand over 10 min: V207 peaked at 19.0 min (13 workers); it was not one of the stands the checker flagged as tight.

### 2026-12-01 17:30 | 8 dashboard check (redone, Chrome DevTools MCP)
- Why redone: the MCP server failed at the start of the run session (Node.js `npx` not on that session's PATH). Fixed and reconnected; the check was then run in a later session against the same, unchanged plan.
- Screenshot: `work/screenshots/2026-12-01_165258_2025-08-30-east-texas-a-m.png` ("This game's plan", East Texas A&M selected, 1440 px wide).
- Console errors: none from the app (same Streamlit 404 probes and one Vega popover warning as the Miami check; see test notes).
- Figures match the run: 24,435 fans (19,742-29,128), 62,340 items / $115,610, 309 workers / $32,136, approval note shown.
- Finding to fix: the checker agent's warning the manager approved against (the ACC effect rests on one season, `05_check_round1_review.md`) is not shown on the dashboard; no "Checker notes" section appears because the script check had 0 findings.
- Full test notes: `work/tests/dashboard_test_2026-12-01.md`.

### 2026-12-01 18:00 | Note added after the run: who took part
- Added at the team's request, after the run. Nothing above it was changed.
- Rinor Halili and Jayden Preiser were both present for this run and planned it together in the same Claude Code
  session. Jayden typed the approval, so "By: Jayden" above is correct as recorded.
