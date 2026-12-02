# Staff notes – 2025-11-01 Miami

- **Workers:** 305 across 8 stands (6.5-hour shifts, $16/hr), sized to the x1.10 food plan.
- **Labor cost:** $31,720, or $1.16 per fan in seats.
- **Expected peak waits:** all 8 stands under the 10-minute target (0 over). Worst is V101 at 9.8 min.
  Others: BEER 8.6, BBQ 8.5, WEST 8.0, V127 7.9, TACO 7.4, EAST 7.2, V207 6.8.
- **Stands at risk:**
  - V101: 104.0 vs max 106.5 transactions per worker (9.8 min), closest to target.
  - BBQ (103.6 vs 103.7, 8.5 min) and BEER (102.7 vs 104.0, 8.6 min): almost no room.
  - WEST (101.4 vs 102.8) and EAST (99.7 vs 101.2): the manager's buffer no longer adds workers (see below).
- **Manual adjustments:** 3 manager floors kept (EAST 67, WEST 68, V101 39); none is above the script's own count now.

## Manager change request (after checker round 1, warning W2)
Source: the manager (Jayden) asked for this change; it was not a checker conflict. Food plan not changed.
- W2 (little slack at EAST, WEST, V101) → added a standby buffer for a crowd ~10% above forecast (Homecoming not in model):
  EAST 61→67 (wait 7.2→4.5 min), WEST 61→68 (8.1→5.6), V101 35→39 (9.8→5.4). No other overrides.
- New totals: 292 workers (+17), $30,368 labor (+$1,768), $1.11 per fan in seats.
- Worst wait now 8.5 min (BBQ, V127); V207 8.4. All 8 stands under 10-minute target.

## Round 2 changes
- R1 (summary described the old 275-worker plan) → rewrote the summary lines to match 04_staff_plan.csv
  (292 workers, $30,368, $1.11/fan, worst 8.5 min BBQ/V127, 3 manager adjustments). Staff script not re-run; CSV unchanged.

## Round 3 re-run (food plan changed to x1.10 on every item, checker W5)
- Re-ran staff_plan.py on the new 03_food_plan.csv with only the manager's three floors (EAST 67, WEST 68, V101 39).
- Totals: 292 → 305 workers (+13), $30,368 → $31,720 (+$1,352), $1.11 → $1.16 per fan. Worst wait 8.5 → 9.8 min (V101).
- Counts changed by the script because expected transactions rose ~10%: BBQ 21→23, BEER 27→29, TACO 21→23,
  V127 35→39, V207 14→16, EAST 67→68 (script needs 68, above the floor). WEST 68 and V101 39 unchanged.
- The floors are no longer binding: the x1.10 demand uses up the buffer. EAST/WEST/V101 waits went back up
  (4.5→7.2, 5.6→8.0, 5.4→9.8 min). No extra overrides added; the manager decides if she wants a buffer on top of x1.10.
