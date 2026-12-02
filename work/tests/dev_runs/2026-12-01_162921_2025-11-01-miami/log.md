# Run 2026-12-01_162921_2025-11-01-miami

Input: `data\raw\game_week_2025-11-01_miami.csv`

### 2026-12-01 16:29:21 | 1 input check: passed

- Game: Miami on Saturday 2025-11-01, kickoff 11:00
- Special event: Homecoming
- Forecast (made 2025-10-25): 62°F at kickoff, feels like up to 70°F, 16% rain
- History cut-off: only games before 2025-11-01 are used.

### 2026-12-01 16:29:22 | 2 forecast (scripts/forecast.py)

- History: 61 games, 2015-09-04 to 2025-10-11 (cut-off 2025-11-01)
- Reported attendance: 33,948 (baseline 34,286)
- Show rate: 80.5%  ->  fans in seats: 27,329 (80% range 22,472-32,186)
- Backtest on 11 games ([2024, 2025]): fans error 3,509 (model) vs 6,982 (baseline). Model beats baseline: True
- Not in model: special_event = Homecoming: no past game in our data is marked with events, so the model cannot measure its effect. Any change for it must be an explicit, logged adjustment.

### 2026-12-01 16:29:24 | 3 food plan (scripts/food_plan.py)

- 53 stand-items, 55,010 units, order cost $95,016
- Expected revenue $291,447 ($10.66/fan); expected waste 1,356 units ($3,074)
- Stand-items with >10% chance of selling out: 17

### 2026-12-01 16:29:25 | 4 staff plan (scripts/staff_plan.py)

- 275 workers, labor $28,600 ($1.05/fan)
- Worst expected peak wait 9.8 min (target 10); stands over target: 0

### 2026-12-01 16:29:26 | 5 checker round 1 of 3 (scripts/check_plan.py): PASS

- [warning] F4 (manager): special_event = Homecoming: no past game in our data is marked with events, so the model cannot measure its effect. Any change for it must be an explicit, logged adjustment.
