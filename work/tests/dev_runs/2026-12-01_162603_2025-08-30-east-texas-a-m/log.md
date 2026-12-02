# Run 2026-12-01_162603_2025-08-30-east-texas-a-m

Input: `data\raw\game_week_2025-08-30_east-texas-a-m.csv`

### 2026-12-01 16:26:03 | 1 input check: passed

- Game: East Texas A&M on Saturday 2025-08-30, kickoff 20:00
- Special event: none
- Forecast (made 2025-08-23): 77°F at kickoff, feels like up to 83°F, 24% rain
- History cut-off: only games before 2025-08-30 are used.

### 2026-12-01 16:26:04 | 2 forecast (scripts/forecast.py)

- History: 57 games, 2015-09-04 to 2024-11-30 (cut-off 2025-08-30)
- Reported attendance: 31,618 (baseline 30,473)
- Show rate: 77.3%  ->  fans in seats: 24,435 (80% range 19,742-29,128)
- Backtest on 13 games ([2023, 2024]): fans error 3,238 (model) vs 6,569 (baseline). Model beats baseline: True

### 2026-12-01 16:26:38 | 3 food plan (scripts/food_plan.py)

- 53 stand-items, 62,340 units, order cost $115,610
- Expected revenue $342,989 ($14.04/fan); expected waste 1,675 units ($3,833)
- Stand-items with >10% chance of selling out: 17

### 2026-12-01 16:27:04 | 4 staff plan (scripts/staff_plan.py)

- 309 workers, labor $32,136 ($1.32/fan)
- Worst expected peak wait 9.8 min (target 10); stands over target: 0

### 2026-12-01 16:27:44 | 5 checker round 1 of 3 (scripts/check_plan.py): PASS

- no findings
