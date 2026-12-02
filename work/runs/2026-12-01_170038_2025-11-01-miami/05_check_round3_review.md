Verdict: FLAGGED_FOR_MANAGER

# Checker review, round 3 of 3: Miami, 2025-11-01, 11:00 kickoff (Homecoming)

Script result (`05_check_round3.json`): PASS, 0 conflicts, 1 warning (F4, Homecoming not in model).
Reviewer: 1 new conflict (R2, food notes). This is the last round, so the verdict is FLAGGED_FOR_MANAGER.

Since round 2: staff notes summary rewritten (R1). At the manager's request the food plan was re-run with x1.10 on all 13 items (W5). The staff plan was re-run on the new food plan with the same three `--min-workers` floors. The forecast did not change.

## What I verified against the numbers
- R1 is fixed. The staff notes summary matches `04_staff_plan.csv`: 23+29+68+23+39+39+16+68 = 305 workers. 305 x 6.5 h x $16 = $31,720, and $31,720 / 27,329 = $1.16 per fan. The worst wait is V101 at 9.8 min, and the per-stand waits match the CSV.
- The x1.10 was applied as stated. For example, EAST hot dogs had demand 1,065 in round 2 and now have 1,171 (1,065 x 1.1 = 1,171.5). Every row has the reason in its `adjustments` column, and the log has it for all 13 items.
- Food totals match the CSV: 53 stand-items, 60,510 units, $104,527 cost, $320,646 revenue, 1,504 waste units, $3,406.52 waste cost.
- The staff counts are the script's own counts: EAST 6,781 / 101.2 = 67.01 -> 68; WEST 6,894 / 102.8 = 67.06 -> 68; V101 4,054 / 106.5 = 38.07 -> 39; V127 3,953 / 103.8 = 38.08 -> 39; BBQ 2,384 / 103.7 = 22.99 -> 23. The notes are right that none of the three manager floors (67, 68, 39) raises a count now. Every stand is at or below its max transactions per worker. All waits are 9.8 min or less.

## Conflicts
- **R2 (owner: food) The sellout-risk line in the food notes describes the old plan.** The notes say "16 stand-items are above 25%" and "Hot dogs, Nachos and Pretzels at 0.26 to 0.30". In the new `03_food_plan.csv`, only **15** stand-items are above 0.25. Two perishables are now below that range: V207 Nachos at **0.23** and V207 Pretzels at **0.21**. (17 items are above 10%, which matches the log.) The count of 16 was correct for the round-1 plan, but it was not updated after the x1.10 re-run.
  **Fix:** Change the line to "15 stand-items are above 25%", and give the perishable range as 0.21 to 0.34 (or name the two V207 items separately). The CSV does not change.

## Warnings for the manager
- **W6 (manager) The x1.10 plan only pays off if the crowd is about 10% larger.** The expected revenue and waste figures assume about 30,060 fans (27,329 x 1.1). If the crowd is the base forecast of 27,329, my rough estimate (normal demand, the same orders, the sd scaled down by 1.1) is: waste about 2,400 units / about $5,400 instead of 1,504 / $3,407, and revenue about $294,000 instead of $320,646. In addition, $11.73 "per fan" is the +10% revenue divided by the base crowd. At the crowd the plan assumes, it is $10.67, which is in line with $10.66 in round 1. Likewise, labor is $1.06 per fan at 30,060 fans, not $1.16. Spending per fan has not gone up.
- **W7 (manager) Staffing now has no buffer beyond the x1.10.** In round 2 the floors gave EAST, WEST and V101 headroom (waits of 4.5, 5.6 and 5.4 min). Now the waits are 7.2, 8.0 and 9.8 min, and BBQ is at 103.6 of 103.7 transactions per worker. These waits already assume +10%. The top of the 80% range is 32,186 fans (+17.8% over the base). At that level V101, BBQ and BEER would likely go over 10 min. The staff notes leave this to you.
- **W8 (staff, record-keeping)** The `adjustment` column in `04_staff_plan.csv` is blank on every row. The log says "EAST raised to 67", but the CSV has 68, set by the script. The floors are passed but do not bind, so the plan is right. Still, the log line could make a reader think a manager override set EAST.
- **W1 (forecast, carried, still open)** The forecast notes still say the backtest misses "do not all lean the same way". The model was low on 10 of 11 backtest games, with a mean miss of -2,736 fans. The x1.10 now partly covers this in practice, but the note was never corrected.
- **W3 / F4 (manager, carried)** Homecoming is not in any model. The x1.10 on food (and the staffing that follows from it) is a judgment call logged as a manager adjustment. The forecast itself is not adjusted.
- **W4 (data, carried)** `forecast_wind_mph_max` = 0 in the input is likely a missing value. No plan uses wind.
