Verdict: PASS

# Checker review, round 1 of 3: East Texas A&M, 2025-08-30, 8:00 pm kickoff

Rule check (`05_check_round1.json`): PASS, 0 conflicts, 0 warnings.

## Conflicts

None. Rule check found none, and the review below found nothing to add.

## What I checked (notes against numbers)

- **Forecast notes match 02_forecast.json.** 24,435 fans = 31,618 x 0.773. The 80% range is 19,742 to 29,128. Drivers match the per-unit effects: ACC +10,163, night +2,297, FCS -416 and -5.7 pts show rate. Similar past games range from 13,702 to 25,344, and only BYU 2024 (25,344) is above 24,435. Backtest MAE is 3,238 for the model vs 6,569 for the baseline. No adjustments, and `adjustments` is empty.
- **Food totals match 03_food_plan.csv.** I re-added the 53 rows: 62,340 units, $115,610 cost, $342,988.90 revenue, 1,675 waste units, $3,833.12 waste cost. $342,989 / 24,435 = $14.04 per fan. By item: Beer 13,600, Water 11,450, Soda 11,120, Hot dogs 6,000. All match the notes.
- **Sellout risk is stated correctly.** 16 rows are above 25%, and all are perishables ordered to the 65-70% rule. The 17 rows above 10% in the log include V207 nachos at 23.5%. The two counts agree.
- **"What moved the order" matches the item effects in 03_food_plan.json, multiplied by 24,435 fans.**
  - Night beer: 0.0609 x 24,435 = 1,488 (note says +1,490).
  - Night hot dogs: 0.0355 x 24,435 = 867 (+870).
  - Heat water: 0.1148 x 0.3 x 24,435 = 842 (+840).
  - Heat soda: 0.057 x 0.3 x 24,435 = 418 (+420).
  - Heat hot dogs: -0.0211 x 0.3 x 24,435 = -155 (-150).
  - ACC soda: 0.0349 x 24,435 = 853 (+850).
- **Food plan matches the game conditions.** The night feature is 1 and heat is 0.3 (77F at kickoff, feels like 83F per the log). Rain is 0, which matches "24% too low to count." The warm-night claim is backed by the heat and night effects above.
- **Staff totals match 04_staff_plan.csv.** 309 workers and $32,136 labor. $32,136 / 24,435 = $1.32 per fan. The worst peak wait is V101 at 9.8 min, and no stand is over 10 min. The at-risk stands named in the notes (V101, BEER, TACO) are the three with the least slack in the CSV.
- **No claims beyond the data.** No special event is listed, and none is adjusted for. Promotions, team record and late weather are correctly listed as unknowns.

## Warnings for the manager

1. **The ACC effect rests on one season.** The +10,163 ACC effect can only be learned from the 2024 home games, and it is the single largest driver of this forecast. The model under-forecast every 2024 ACC-era backtest game by 2,970 to 5,912 fans (BYU, TCU, Florida State, Pittsburgh, Boston College, California) and also missed Houston Christian, the 2024 opener, by 2,975. The notes say this lean is now absorbed. That is plausible, but there is only one season to show it. Actual fans could land well away from 24,435 in either direction.
2. **Staffing is set for the middle forecast, not the high end.** V101 (9.8 min), BEER (8.8 min) and TACO (8.7 min) have almost no slack: they are at 0.5 to 1.8 tx/worker below the target limit. If the crowd reaches the top of the 80% range (29,128, which is 19% above 24,435), these stands would likely go over the 10-minute target. Consider a `--min-workers` buffer at V101 if you expect the opener crowd to run high.
3. **Hot food is planned to sell out about 1 time in 3.** BBQ sandwiches (34%), tacos (34%) and hot dogs/nachos/pretzels (26-30%) follow the profit rule on purpose. Expect some stands to run out late in the game.
