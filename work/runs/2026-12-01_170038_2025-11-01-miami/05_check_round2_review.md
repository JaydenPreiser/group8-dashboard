Verdict: CONFLICTS

# Checker review, round 2 of 3: Miami, 2025-11-01, 11:00 kickoff (Homecoming)

Script result (`05_check_round2.json`): PASS, 0 conflicts, 1 warning (F4, Homecoming not in model).
Reviewer: 1 new conflict (R1, staff notes). The verdict changes to CONFLICTS.

Since round 1, only the staff plan changed (manager-requested `--min-workers` buffers at EAST, WEST, V101).
Forecast and food plan files are the same as in round 1, so the round-1 checks on them still hold.

## What I verified against the numbers
- Staff CSV: 21+27+67+21+39+35+14+68 = 292 workers. 292 x 6.5 h x $16 = $30,368. $30,368 / 27,329 fans = $1.11 per fan. These match the "Manager change request" section of the notes.
- Buffer sizing matches the stated reason (crowd ~10% above forecast): EAST 6,164 x 1.1 / 101.2 = 67.0 -> 67; WEST 6,266 x 1.1 / 102.8 = 67.05 -> 68; V101 3,683 x 1.1 / 106.5 = 38.0 -> 39. Each override has a written reason in the `adjustment` column, and the reason points to a real number (+10% is inside the 80% range top of 32,186 fans, +17.8%).
- Every stand is at or under its max transactions per worker, and every peak wait is 8.5 min or less (BBQ and V127 8.5, V207 8.4).

## Conflicts
- **R1 (owner: staff) The top of the staff notes still gives the old plan.** The summary lines say "Workers: 275", "Labor cost: $28,600, or $1.05 per fan", "Worst is V101 at 9.8 min", "EAST 7.2, WEST 8.1", lists V101/EAST/WEST as at-risk stands, and says "No manual adjustments this pass." The CSV now has 292 workers, $30,368, $1.11 per fan, V101 5.4 min, EAST 4.5, WEST 5.6, and 3 manual adjustments. The correct numbers appear only in the appended section at the bottom, so anyone reading the summary sees the wrong plan.
  **Fix:** Rewrite the summary lines (workers, labor cost, per-fan cost, waits per stand, stands at risk, adjustments) to match `04_staff_plan.csv`. Keep the manager-request section as the reason for the change. No change to the CSV.

## Warnings for the manager
- **W5 (manager) Staff is sized for +10% fans but food is not.** The food plan is still for 27,329 fans. If the crowd is 10% higher (about 30,060), several perishable items would expect demand above their order: EAST hot dogs 1,065 x 1.1 = 1,172 vs 1,160 ordered; WEST hot dogs 1,227 vs 1,210; BBQ sandwich 1,484 vs 1,440; TACO tacos 1,239 vs 1,210. Their sellout chance would go from about 0.28 to 0.35 up to about 0.5 or higher. Items that keep (drinks, beer, candy) are ordered about 1.65 sd above demand, so they would mostly hold (e.g. EAST soda 1,811 vs 2,050). This may be what you want (selling out of perishables costs less than waste), but it is your call, and it should be a conscious one.
- **W1 (forecast, carried from round 1)** The forecast notes still say the backtest misses "do not all lean the same way", citing only Syracuse and Stanford. Across all 11 backtest games the model was low on 10. The forecast was not changed, so this is still open.
- **W3 / F4 (manager, carried)** Homecoming is not in any model. The staff buffer is the only response to it so far. Forecast and food have no adjustment.
- **W4 (data, carried)** `forecast_wind_mph_max` = 0 in the input is likely a missing value. No plan uses wind.
