Verdict: PASS

# Checker review, round 1 of 3: Miami, 2025-11-01, 11:00 kickoff (Homecoming)

Script result (`05_check_round1.json`): PASS, 0 conflicts, 1 warning (F4, Homecoming not in model).
Reviewer: no new conflicts. The verdict stays PASS.

## What I verified against the numbers
- Forecast: 33,948 x 0.805 = 27,329 fans. The 80% range 22,472 to 32,186 equals 27,329 +/- 1.2816 x 3,790. The similar-game range (24,178 to 29,170) and the backtest misses quoted in the notes (California -5,912, Boston College -4,582, Syracuse -929, Stanford +4,253) all match `02_forecast.json`.
- Food: the totals match the CSV (53 stand-items, 55,010 units, $95,016 cost, $291,447 revenue, $10.66 per fan, 1,356 waste units, $3,074 waste cost, 16 items over 25% sellout risk). The condition effects in the notes match `item_effects_per_unit` x 27,329 fans. Early kickoff: beer -2,520, premium beer -598, hot dogs -749, nachos -421, water +440. ACC: beer +894, soda +752, water +653. Heat, cold and rain are all 0, which fits the input weather (62F at kickoff, feels-like 70F, 16% rain). Perishables are ordered about 0.4 to 0.8 sd above demand and keep items about 1.65 sd above, which matches the stated rules.
- Staff: 275 workers (the stand counts add up). 275 x 6.5 h x $16 = $28,600, which is $1.05 per fan. Every stand's transactions per worker is at or below its maximum, and every peak wait is 10 min or less.
- Adjustments: none in any plan. All three notes leave Homecoming to the manager, and they agree with each other.

## Conflicts
None.

## Warnings for the manager
- **W1 (forecast) The reason for "no adjustment" rests on part of the backtest.** The notes cite only Syracuse (-929) and Stanford (+4,253) to say that "the misses do not all lean the same way". Across all 11 backtest games the model was low on 10, with a mean error of -2,736 fans. On the 4 games from 2025 it was low on 3 of 4, with a mean of -484. The 2025 mean is small next to the 3,790 sd, so leaving the forecast unadjusted can be defended. The note should still say this. Also, Stanford was the only over-prediction, and the notes call it the "closest match", but it was a hot game (feels-like 91.2F, against 70F forecast here). Heat lowers show rate by 2.2 pts in this model. So Stanford is a weaker comparison than the notes suggest.
- **W2 (staff) Little room if the crowd comes in high.** EAST is at 101.1 of 101.2 transactions per worker, WEST at 102.7 of 102.8, and V101's peak wait is 9.8 min. The top of the 80% range is 32,186 fans (+17.8%), and the model has tended to come in low (see W1). If the crowd is near that top, EAST, WEST and V101 would likely go over the 10-minute target. Consider having standby workers for these stands.
- **W3 (manager) Homecoming (F4).** It is not in any model. Homecoming usually draws more people. The forecast already puts reported attendance at 33,948, above the 33,200 seats (allowed, per D8). Any increase has to be an explicit, logged `--adjust`.
- **W4 (data) Wind.** The input lists `forecast_wind_mph_max` = 0. A full day with no wind at all is unlikely, so this may be a missing value saved as 0. No plan uses wind, so nothing changes, but the input source should be checked.
