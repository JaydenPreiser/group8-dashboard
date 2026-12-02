# How every number is made (East Texas A&M and Miami, 2025)

Numbers below are from the script-only test runs in `work/tests/dev_runs/` (1 Dec 2026). The official runs
will use the same scripts, so they should match unless an agent or the checker adjusts something.

There are three kinds of numbers, and it matters which is which in the Q&A:

| Kind | Where it comes from | Who chose it |
|---|---|---|
| **Real data** | CollegeFootballData (games, attendance) and Open-Meteo (weather) | nobody; it is what happened |
| **Assumptions** | Our estimates, written in `generator/` (hidden; listed in `generator/hidden_assumptions.md`) and `planning_config.json` | us (Claude proposed, we reviewed) |
| **Calculated** | The `/plan-game` scripts, from real data + generated history | the scripts; the agents only run and explain them |

---

## 1. The input: the game-week file (`generator/make_game_week.py`)

| Value | East Texas A&M | Miami | How |
|---|---|---|---|
| Date, kickoff, opponent, conference, FCS/FBS | Sat 30 Aug, 8:00 pm, Southland, FCS | Sat 1 Nov, 11:00 am, ACC, FBS | Real, from CollegeFootballData. Kickoff converted from UTC to Dallas time |
| Special event | none | Homecoming | From you (D14) |
| Forecast temp at kickoff | 77°F | 62°F | The game-week file's weather forecast, made by the generator (D13) |
| Forecast "feels like" max | 83°F | 70°F | Same |
| Rain chance | 24% | 16% | Same |
| Wind | 3 mph | 0 mph | Same |

How the generator makes the forecast (the actual weather and the forecast error) is hidden from the agents:
`generator/hidden_assumptions.md`, section 1.

---

## 2. Assumptions behind the generated history (hidden from the agents)

The assumptions that made the past sales, staffing and gate scans are hidden from the planning agents
(CLAUDE.md rule 3). They are in `generator/hidden_assumptions.md`, which the agents may not open; see decisions.md D11 and D20.

---

## 3. The crowd forecast (`scripts/forecast.py`)

The model only sees games before the game being planned: 57 games for East Texas A&M (through Nov 2024),
61 for Miami (through 11 Oct 2025).

**Two models, fitted with ridge regression** (a standard regression that shrinks effects a little so 60 games
do not produce wild numbers):
1. *Reported attendance* from: ACC season, FCS opponent, conference game, rival, early/night kickoff, heat, cold,
   rain, and last season's average attendance.
2. *Show rate* (fans scanned ÷ reported attendance) from the same game features.

What it learned (show rate): FCS opponent −5.7 pts, kickoff before 1 pm −3.8 pts, rain −5.8 pts, rival +4.1 pts,
ACC season +3.2 pts. The comparison with the hidden values is in `generator/hidden_assumptions.md`, section 3.

| Value | East Texas A&M | Miami | How |
|---|---|---|---|
| Reported attendance | 31,618 | 33,948 | Attendance model. ACC season pushes up; FCS opponent slightly down |
| Show rate | 77.3% | 80.5% | ETAMU: FCS opponent pulls it down. Miami: 11 am kickoff pulls it down, ACC conference game up |
| **Fans in seats** | **24,435** | **27,329** | Reported × show rate |
| 80% range | 19,742–29,128 | 22,472–32,186 | ± 1.28 × the backtest's typical error (3,662 / 3,790 fans) |
| Baseline (old way) | 30,473 | 34,286 | Average reported attendance of 2024 games of the same type (non-conference / conference) |
| Backtest error, model | 3,238 fans | 3,509 fans | Each 2023–24 game (or 2024–25 for Miami) predicted from earlier games only; average miss |
| Backtest error, baseline | 6,569 fans | 6,982 fans | Same games, predicted the old way |

---

## 4. The food plan (`scripts/food_plan.py`)

**Step 1, true past demand.** When an item sold out, sales understate demand. Demand is estimated as
sold × (300 minutes open ÷ minutes until it sold out). An item gone after 200 minutes → sold × 1.5.

**Step 2, items per fan for this game.** A ridge model per item on heat, cold, early, night, rain, ACC, rival.

| Per fan | East Texas A&M (night, warm) | Miami (11 am, mild) | Why they differ |
|---|---|---|---|
| Hot dogs | 0.226 | 0.166 | night +0.036, morning −0.027 |
| Domestic beer | 0.439 | 0.277 | night +0.061, morning −0.092 |
| Water | 0.370 | 0.340 | ETAMU slightly warm (feels 83°F) |
| Spend per fan | $14.04 | $10.66 | |

**Step 3, stand shares.** Each stand's share of an item over the 8 most recent games. Hot dogs: East 25%,
West 24%, Value 101 22%, Value 127 22%, Value 207 7–8%.

**Step 4, how many to order (the newsvendor rule, D15).**
- *Perishable food* (hot food, BBQ, tacos): order up to the point where the chance of selling the last unit =
  (price − cost) ÷ price. Hot dog at a value stand: ($5 − $1.50) ÷ $5 = **70%**, so a **30% chance of selling out**.
  Food cost is an estimate: 30% of price for hot food, 35% for BBQ/tacos.
- *Items that keep* (drinks, snacks, beer): leftovers go back to stock, so order to a **95%** chance of not selling out.
- Orders are rounded up to 10s.
- Uncertainty combines the crowd forecast's error (15% for ETAMU), the item model's error, and normal game-to-game randomness.

**Worked example: hot dogs at Value Stand 101**

| | East Texas A&M | Miami |
|---|---|---|
| Expected demand | 24,435 fans × 0.226 × 21.9% = **1,205** | 27,329 × 0.166 × 21.5% = **975** |
| Uncertainty (1 standard deviation) | 200 | 153 |
| Order (70% level: +0.52 standard deviations) | 1,205 + 0.52 × 200 → **1,310** | 975 + 0.52 × 153 → **1,060** |
| Chance of selling out | 30% | 29% |
| Expected sold / thrown out | 1,167 / 143 ($215) | 947 / 113 ($169) |

**Worked example: water at East Main** (keeps, 95% level = +1.645 standard deviations):
ETAMU 1,461 expected + 1.645 × 231 → **1,850**; Miami 1,430 + 1.645 × 213 → **1,790**. Leftovers go back to stock, not waste.

| Totals | East Texas A&M | Miami |
|---|---|---|
| Units ordered | 62,340 | 55,010 |
| Order cost (estimated food cost) | $115,610 | $95,016 |
| Expected revenue | $342,989 | $291,447 |
| Expected waste | 1,675 units, $3,833 | 1,356 units, $3,074 |

---

## 5. The staff plan (`scripts/staff_plan.py`)

1. Purchases per stand = expected items sold ÷ 1.6 items per purchase (the 1.6 is measured from past sales and purchase counts).
2. From each stand's own past games: the most purchases per worker that still kept the peak line at or under
   **10 minutes** (our target; the proposal said "a set target"). Taken as the 90th percentile of those games.
3. Workers = purchases ÷ that number, rounded up; at least 2 per stand.
4. Expected wait = the median wait of the 5 past games at that stand with the closest purchases per worker.
5. Cost = workers × 6.5 h × $16 (latest wage in the records).

**Worked example: Value Stand 101.** 15 past games there kept the peak wait ≤ 10 min, at up to 106.5 purchases per worker.

| | East Texas A&M | Miami |
|---|---|---|
| Expected purchases | 4,294 | 3,683 |
| Workers | 4,294 ÷ 106.5 = 40.3 → **41** | 3,683 ÷ 106.5 = 34.6 → **35** |
| Expected peak / average wait | 9.8 / 4.4 min | 9.8 / 4.4 min |
| Cost | $4,264 | $3,640 |

| Totals | East Texas A&M | Miami |
|---|---|---|
| Workers | 309 | 275 |
| Labor cost | $32,136 | $28,600 |
| Labor per fan | $1.32 | $1.05 |
| Worst expected peak wait | 9.8 min | 9.8 min |

---

## 6. The checker (`scripts/check_plan.py`)

Both passed round 1. Miami got one warning: Homecoming is not in the model (D14).
Rules: conflict if a stand-item has > 35% sellout chance, an order > 2× the most ever demanded there, a staff plan
older than the food plan, a wait over 10 min, or a missing order. Warnings: a forecast range wider than 40% of the forecast, items per fan
outside the past range, waste > 10% of order cost, labor per fan above the past range, anything the model cannot measure.

---

## 7. Settings in `planning_config.json` (our choices)

| Setting | Value | Why |
|---|---|---|
| Food cost share | hot food 30%, snacks 25%, BBQ/tacos 35%, ice pops 30%, drinks 20%, beer 30% | Typical concession margins; estimate |
| Service level for items that keep | 95% | Leftovers are not lost, so running out is the bigger risk |
| Peak wait target | 10 min | Our "set target" from the proposal |
| Minimum workers per stand | 2 | A stand cannot run with one person |
| Recent games for stand shares | 8 | About the last season; stand patterns change |
| Agent adjustment limits | ×0.67 to ×1.5 | Bigger changes are the manager's call |
| Checker rounds | 3 | From the proposal |
