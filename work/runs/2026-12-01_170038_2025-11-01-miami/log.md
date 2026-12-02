# Run 2026-12-01_170038_2025-11-01-miami

Input: `data\raw\game_week_2025-11-01_miami.csv`

### 2026-12-01 17:00:38 | 1 input check: passed

- Game: Miami on Saturday 2025-11-01, kickoff 11:00
- Special event: Homecoming
- Forecast (made 2025-10-25): 62°F at kickoff, feels like up to 70°F, 16% rain
- History cut-off: only games before 2025-11-01 are used.

### 2026-12-01 17:00:43 | 2 forecast (scripts/forecast.py)

- History: 61 games, 2015-09-04 to 2025-10-11 (cut-off 2025-11-01)
- Reported attendance: 33,948 (baseline 34,286)
- Show rate: 80.5%  ->  fans in seats: 27,329 (80% range 22,472-32,186)
- Backtest on 11 games ([2024, 2025]): fans error 3,509 (model) vs 6,982 (baseline). Model beats baseline: True
- Not in model: special_event = Homecoming: no past game in our data is marked with events, so the model cannot measure its effect. Any change for it must be an explicit, logged adjustment.

### 2026-12-01 17:01:04 | 3 food plan (scripts/food_plan.py)

- 53 stand-items, 55,010 units, order cost $95,016
- Expected revenue $291,447 ($10.66/fan); expected waste 1,356 units ($3,074)
- Stand-items with >10% chance of selling out: 17

### 2026-12-01 17:01:35 | 4 staff plan (scripts/staff_plan.py)

- 275 workers, labor $28,600 ($1.05/fan)
- Worst expected peak wait 9.8 min (target 10); stands over target: 0

### 2026-12-01 17:01:53 | 5 checker round 1 of 3 (scripts/check_plan.py): PASS

- [warning] F4 (manager): special_event = Homecoming: no past game in our data is marked with events, so the model cannot measure its effect. Any change for it must be an explicit, logged adjustment.

### 2026-12-01 17:04:12 | 4 staff plan (scripts/staff_plan.py)

- 292 workers, labor $30,368 ($1.11/fan)
- Worst expected peak wait 8.5 min (target 10); stands over target: 0
- EAST raised to 67: Manager (Jayden) asked for a buffer for a crowd ~10% above forecast (Homecoming not in model; checker W2)
- WEST raised to 68: Manager (Jayden) asked for a buffer for a crowd ~10% above forecast (Homecoming not in model; checker W2)
- V101 raised to 39: Manager (Jayden) asked for a buffer for a crowd ~10% above forecast (Homecoming not in model; checker W2)

### 2026-12-01 17:04:50 | 5 checker round 2 of 3 (scripts/check_plan.py): PASS

- [warning] F4 (manager): special_event = Homecoming: no past game in our data is marked with events, so the model cannot measure its effect. Any change for it must be an explicit, logged adjustment.

### 2026-12-01 17:06:13 | 3 food plan (scripts/food_plan.py)

- 53 stand-items, 60,510 units, order cost $104,527
- Expected revenue $320,646 ($11.73/fan); expected waste 1,504 units ($3,407)
- Stand-items with >10% chance of selling out: 17
- Adjustment BBQSAND x1.1: Manager (Jayden) asked for +10% on every item to match the staff buffer for a possible Homecoming crowd (checker W5)
- Adjustment BEER x1.1: Manager (Jayden) asked for +10% on every item to match the staff buffer for a possible Homecoming crowd (checker W5)
- Adjustment CANDY x1.1: Manager (Jayden) asked for +10% on every item to match the staff buffer for a possible Homecoming crowd (checker W5)
- Adjustment HOTDOG x1.1: Manager (Jayden) asked for +10% on every item to match the staff buffer for a possible Homecoming crowd (checker W5)
- Adjustment ICEPOP x1.1: Manager (Jayden) asked for +10% on every item to match the staff buffer for a possible Homecoming crowd (checker W5)
- Adjustment NACHOS x1.1: Manager (Jayden) asked for +10% on every item to match the staff buffer for a possible Homecoming crowd (checker W5)
- Adjustment POPCORN x1.1: Manager (Jayden) asked for +10% on every item to match the staff buffer for a possible Homecoming crowd (checker W5)
- Adjustment PREMBEER x1.1: Manager (Jayden) asked for +10% on every item to match the staff buffer for a possible Homecoming crowd (checker W5)
- Adjustment PRETZEL x1.1: Manager (Jayden) asked for +10% on every item to match the staff buffer for a possible Homecoming crowd (checker W5)
- Adjustment SODA x1.1: Manager (Jayden) asked for +10% on every item to match the staff buffer for a possible Homecoming crowd (checker W5)
- Adjustment SPORTS x1.1: Manager (Jayden) asked for +10% on every item to match the staff buffer for a possible Homecoming crowd (checker W5)
- Adjustment TACOS x1.1: Manager (Jayden) asked for +10% on every item to match the staff buffer for a possible Homecoming crowd (checker W5)
- Adjustment WATER x1.1: Manager (Jayden) asked for +10% on every item to match the staff buffer for a possible Homecoming crowd (checker W5)

### 2026-12-01 17:06:45 | 4 staff plan (scripts/staff_plan.py)

- 305 workers, labor $31,720 ($1.16/fan)
- Worst expected peak wait 9.8 min (target 10); stands over target: 0
- EAST raised to 67: Manager (Jayden) asked for a buffer for a crowd ~10% above forecast (Homecoming not in model; checker W2)
- WEST raised to 68: Manager (Jayden) asked for a buffer for a crowd ~10% above forecast (Homecoming not in model; checker W2)
- V101 raised to 39: Manager (Jayden) asked for a buffer for a crowd ~10% above forecast (Homecoming not in model; checker W2)

### 2026-12-01 17:07:20 | 5 checker round 3 of 3 (scripts/check_plan.py): PASS

- [warning] F4 (manager): special_event = Homecoming: no past game in our data is marked with events, so the model cannot measure its effect. Any change for it must be an explicit, logged adjustment.

### 2026-12-01 17:09:15 | 6 manager decision: APPROVED

- By: Jayden
- Note: Approved after 3 checker rounds (FLAGGED_FOR_MANAGER). Manager asked for a +10% Homecoming buffer on food (x1.10 all items) and staff. Open conflict R2 is a notes miscount only (16 vs 15 items over 25% sellout); the CSV is correct.
- Written to db/gameday.db tables plans, plan_food, plan_staff, plan_findings

### 2026-12-01 17:09:17 | 7 score against what happened (generator/score_plan.py)

Fans in seats: forecast 27,329, actual 28,827 (error -1,498; in 80% range: True).
Reported attendance: forecast 33,948, baseline 34,286, actual 35,074.

| Measure | Our plan | Old manager | Better |
|---|---|---|---|
| Food thrown out (units) | 2,214 | 2,075 | old |
| Food thrown out ($ cost) | 5,677.95 | 6,372.65 | ours |
| Stand-items that sold out | 2 | 16 | ours |
| Sales lost to sellouts ($) | 115.0 | 11,541.0 | ours |
| Revenue ($) | 290,246.0 | 278,820.0 | ours |
| Workers | 305 | 164 | old |
| Labor cost ($) | 31,720.0 | 17,056.0 | old |
| Labor cost per fan ($) | 1.1 | 0.59 | old |
| Average line wait (min) | 2.5 | 15.7 | ours |
| Worst peak line wait (min) | 7.5 | 45.0 | ours |
| Stands over 10-min wait | 0 | 8 | ours |
| Revenue minus food, waste and labor ($) | 174,735.65 | 180,112.0 | old |

### Dashboard check
Not done in this session: the chrome-devtools MCP server failed to connect at session start, so no screenshot was taken and console errors were not checked. Manager told. To redo: start `streamlit run app/app.py`, retry the MCP server, save to `work/screenshots/2026-12-01_170038_2025-11-01-miami.png`.

### Summary
- Input: `data/raw/game_week_2025-11-01_miami.csv` (input check passed; Homecoming listed as special event, not in any model).
- Forecast: 27,329 fans in seats (80% range 22,472-32,186); 33,948 reported (over 33,200 seats, flagged per D8) x 80.5%; backtest MAE 3,509 vs baseline 6,982. No adjustment.
- Round 1: PASS (warnings: forecast leans low, thin slack at EAST/WEST/V101, Homecoming, wind 0).
- Manager change 1: staff floors EAST 67, WEST 68, V101 39 (crowd ~10% above forecast).
- Round 2: CONFLICTS (staff notes out of date; fixed). Warning W5: food not sized for +10%.
- Manager change 2: food x1.10 on all 13 items. Staff re-run against it: 305 workers, $31,720; manager floors now equal the script's own counts.
- Round 3: FLAGGED_FOR_MANAGER. Open conflict R2: food notes say 16 items over 25% sellout, CSV has 15 (notes only).
- Decision: APPROVED by Jayden (manager) in this conversation, with the open conflict noted.
- Score (after decision): actual fans 28,827 (forecast -1,498, inside 80% range; +5.5% vs forecast, about half the buffer). Ours vs old manager: sellouts 2 vs 16; lost sales $115 vs $11,541; waste $5,678 vs $6,373; labor $31,720 vs $17,056; avg line 2.5 vs 15.7 min; worst peak 7.5 vs 45 min; stands over 10 min 0 vs 8; net $174,736 vs $180,112 (old manager ahead by ~$5,400). The unbuffered dev run of the same game (work/tests/dev_runs) netted $179,971, so the Homecoming buffer cost about $5,200 net for a 1.3-minute shorter average line and 4 fewer sellouts.

### 2026-12-01 17:30 | 8 dashboard check (redone, Chrome DevTools MCP)
- Why redone: the MCP server failed at the start of the run session (Node.js `npx` not on that session's PATH). Fixed and reconnected; the check was then run in a later session against the same, unchanged plan.
- Screenshot: `work/screenshots/2026-12-01_170038_2025-11-01-miami.png` ("This game's plan", Miami selected, 1440 px wide).
- Console errors: none from the app. Browser-only noise: two 404s on `/<page>/_stcore/health` (Streamlit probing, then succeeds at `/_stcore/health`); Vega "translate(30,Infinity)" errors while charts first draw on the forecast/food/staff pages (charts then render correctly); one form-field accessibility notice.
- Page load: about 0.5 s (DOMContentLoaded 528 ms).
- Finding to fix: the yellow box says "See the list below" but open conflict **R2** (from `05_check_round3_review.md`) is not listed. The page shows only the rule-check script's findings (`05_check_round3.json`), not the checker agent's. CLAUDE.md rule 8 says conflicts left after round 3 must be flagged on the dashboard.
- Full test notes: `work/tests/dashboard_test_2026-12-01.md`.

### 2026-12-01 18:00 | Note added after the run: who took part
- Added at the team's request, after the run. Nothing above it was changed.
- Rinor Halili and Jayden Preiser were both present for this run and planned it together in the same Claude Code
  session. Jayden typed the approval, so "By: Jayden" above is correct as recorded.
