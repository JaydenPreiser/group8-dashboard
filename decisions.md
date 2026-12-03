# Decisions log

Write each main choice down when we make it: the options, what we chose, why, and the evidence.
The presentation (3:30–5:00) and the synthesis both draw from this file. Each of us presents one decision.
Mark who made the call. "Claude suggested X" is fine as long as we say why *we* kept it.

Template:

```
## D#: <short title>  (YYYY-MM-DD, who)
- Options:
- Choice:
- Why:
- Evidence: (file, log entry, test result)
```

---

## D1: Plan one week ahead, not live on game day  (from proposal, Rinor & Jayden)
- Options: live in-game tools using stadium sensors (like Verizon, Armored Things); a week-ahead plan from public data and past sales.
- Choice: week ahead.
- Why: food orders and worker shifts have to be set before game day; we have no sensor data.
- Evidence: proposal sections 3–4.

## D2: Forecast fans in seats with a show rate, not reported attendance  (from proposal)
- Options: plan food from reported attendance; plan from reported attendance × show rate.
- Choice: show rate.
- Why: reported attendance counts tickets, not people buying food.
- Evidence: the show rate is not a fixed number. `scripts/forecast.py` learns it from past games as fans scanned in
  (table `gate_scans`) ÷ reported attendance, using the same game features as the attendance forecast
  (`work/how_the_numbers_work.md`, "What it learned"). Official runs, `02_forecast.json` → `forecast`:
  East Texas A&M 31,618 reported × 77.3% = **24,435** fans in seats; Miami 33,948 × 80.5% = **27,329**.
  Planning from reported attendance would have sized food and staff for 7,183 (East Texas A&M) and 6,619 (Miami)
  more fans than the forecast in seats.
  Scored after the decision (`07_score.md`): actual fans in seats were 26,001 and 28,827, both inside the 80% range.

## D3: Generate the sales data and hide the formula from the agents  (from proposal)
- Options: find real concession sales (not public); generate sales tied to real attendance, weather and kickoff.
- Choice: generate, and keep `generator/` off-limits to the planning agents (CLAUDE.md rule 3).
- Why: no public sales data exists; if agents could read the formula, their "forecast" would just copy it back.
- Evidence: all four agent files say "Never open `generator/`" (`.claude/agents/*.md`, Rules). Each generator file
  starts "HIDDEN FROM THE PLANNING AGENTS (CLAUDE.md rule 3)". `generator/score_plan.py` refuses to score a run
  that is not yet approved or rejected (lines 71–72), so the hidden truth cannot shape a plan. The model still
  learned show-rate effects close to the hidden ones, which shows it learned from the records, not the formula
  (comparison table in `generator/hidden_assumptions.md`, section 3, kept there so the agents cannot see the hidden values). Data files: `data/raw/sales_history_2026-12-01.csv`
  and others, loaded into `sales` (3,551 rows) and `staffing` (536 rows).

## D4: Four agents (forecast, food, staff, checker) with a 3-round cap  (from proposal)
- Options: one agent does everything; a main session plus a reviewer; four roles with a checker loop.
- Choice: four roles; the checker sends plans back up to 3 rounds, then flags conflicts for the manager.
- Why: each plan needs different inputs; a separate checker catches conflicts (e.g. staff too few for the food volume). The cap keeps runs finite.
- Evidence: run logs in `work/runs/`.
  East Texas A&M: 1 round, checker verdict PASS with 3 warnings for the manager (`05_check_round1_review.md`).
  Miami used all 3 rounds (`log.md`, 17:01–17:07):
  - Round 1: PASS with warnings W1–W4 (thin staff slack, forecast leans low). Manager added standby workers.
  - Round 2: CONFLICTS. R1: the staff notes still described the old plan. It was sent back to the staff agent and fixed.
  - Round 3: FLAGGED_FOR_MANAGER. R2: the food notes count was out of date (16 vs 15 items). Left open at the
    3-round cap, shown on the dashboard, and approved with the conflict noted.
  The separate checker caught two real errors in the other agents' notes that the rule-check script (`check_plan.py`,
  PASS in all 3 rounds) did not catch.

## D5: SQLite + Streamlit  (from proposal)
- Options: CSV files only; SQLite; a server database.
- Choice: SQLite locally, with the option of the class MySQL database for the cloud bonus.
- Why: one file, no server, works with pandas and Streamlit; easy to copy to MySQL later.
- Evidence: `db/gameday.db` is one 316 KB file with 14 tables: games 67, gate_scans 67, sales 3,551, staffing 536,
  stands 8, menu 13, stand_menu 53, plans 2, plan_food 106, plan_staff 16, plan_findings 1, plan_scores 2,
  data_flags 13, load_log 6. `scripts/load_history.py` checks every row first and loads nothing if any check fails
  (all-or-nothing; `work/tests/test_results.md`: the database still had 3,551 rows after the broken-file test).
  The dashboard (`app/app.py`) reads decided plans and scores from it. Each table is plain rows and columns, so a
  copy to the class MySQL database would need no changes to the tables.

## D6: If short on time, cut staffing first  (from proposal)
- Choice: keep forecast + food plan; staffing is the first to go.

## D7: Raw files are never overwritten; each pull gets a dated file name  (2026-12-01, Jayden)
- Options: overwrite `games.json` on each pull; write a new dated file each time.
- Choice: dated files; scripts refuse to overwrite an existing raw file.
- Why: the assignment says files in `data/raw/` are never edited, and dated files let us show exactly what each run used.
- Evidence: `scripts/pull_games.py`, `scripts/pull_weather.py`.

## D8: Attendance over capacity is flagged, not stopped  (2026-12-01, Jayden, from checking the first pull)
- Options: stop on anything above 33,200 (first draft of CLAUDE.md rule 2); flag above 33,200 and stop only above 40,000.
- Choice: flag 33,200–40,000; stop above 40,000 or below 0.
- Why: the first real pull had 7 Ford Stadium games above 33,200 (max 35,569, TCU 2022). The first rule would have stopped every run on true data.
- Evidence: `data/raw/cfbd_games_2026-12-01.json`; the pull check on 2026-12-01.

## D9: Which games to train on  (2026-12-01, Rinor & Jayden)
- **2020 left out.** COVID seating limits capped every game at 7,898, so they say nothing about a normal game day. They stay in the database with `exclude_reason = 'covid_2020'` so we can show what was left out and why.
- **2023 duplicate is real.** We checked the box scores: Louisiana Tech (2 Sep) and Navy (25 Nov) both reported 21,490. Both kept; the flag now says "verified" (`VERIFIED_ATTENDANCE` in `scripts/clean_games.py`).
- **All other seasons kept, 2015–2025 (63 games).** Options were: keep all; keep only ACC seasons 2024+ (13 games, too few to test on); keep all with an ACC-era marker. We keep all; the `acc_era` column marks 2024+, and we explain the ACC move (attendance about 15–29k before, about 27–35k after) in the presentation.

What the first pull showed (67 Ford Stadium home games, 2015–2025):
- 2020: all 4 games list exactly 7,898 (COVID limits). Not normal game days.
- 2023: Louisiana Tech and Navy both list exactly 21,490. Possibly a copied value; check against box scores.
- 2024 on (ACC move): attendance jumps from about 15–29k to about 27–35k. Older seasons may mislead the forecast.
- 3 "home" games were at neutral sites (2017 bowl, 2024 ACC title game, 2025 bowl). Excluded.
- Options: use all seasons; drop 2020; drop 2020 and weight 2024+ higher or add an "ACC era" factor.

## D10: Stands and prices: SMU sources first, estimates marked; files in data/raw  (2026-12-01, Rinor & Jayden)
- Options for the source: a menu from us; web search of SMU sources; an invented list. Options for where: `generator/` (hidden) or `data/raw/` (visible to agents).
- Choice: searched smumustangs.com first; every row in `data/raw/menu_2026-12-01.csv` and `stands_2026-12-01.csv` has a `basis` column saying "source" or "estimate" with a link. Files go in `data/raw/`, because the food and staff agents need stands and prices. Only the sales *formula* stays hidden.
- What SMU confirms: value stands at Sections 101 & 127 with a $5 hot dog and $4 soda (2023); value pricing rose each year ($3 hot dog in 2021, $4 in 2022, $5 in 2023); value beer $5 (2021), then $6 at Sec 127 (2022); BBQ and taco stands near 116 and 107; 130 concession locations and a gourmet ice pop vendor (2024); cashless, open 90 minutes before kickoff.
- What we estimated: all regular (non-value) prices, value nachos/pretzel/water/beer in 2026, and the East/West main and Beer stand locations. No SMU price list after 2023 was found; SMU's article pages load by JavaScript and could not be read in full.
- Simplification: 8 stands stand in for SMU's 130 locations. Vendor stands use generic names ("BBQ Stand"), so generated sales are not tied to a real business.
- Evidence: the source URLs in the CSVs.

## D11: How the generated history works  (2026-12-01; reviewed and agreed by Rinor & Jayden 2026-12-02)
- `generator/generate_history.py` makes 3 files in `data/raw/` for all 67 games: `sales_history` (per game, stand, item: ordered, sold, wasted, returned, sold out and when, revenue), `staffing_history` (workers, labor cost, transactions, average and peak line wait) and `gate_scans` (fans scanned in).
- Built on the real games: reported attendance × a hidden show rate gives the fans in seats, and the game's conditions (kickoff time, weather, opponent, season) change what they buy. The values and which way each condition pushes are in `generator/hidden_assumptions.md` (section 2), hidden from the agents (D20).
- The agents see only what a real manager would have: orders, sales, waste, sellouts, staff, waits and scans. Never the true demand or show rate.
- "Today's" manager is built in: each game she orders and staffs from last season's records using simple rules of thumb (the exact rule is in `generator/hidden_assumptions.md`, section 2). This is the baseline our plans must beat (proposal goals).
- All sales are valued at the 2026 menu prices, so revenue is comparable across seasons.
- Same inputs → identical files (fixed seed 4336; checked by running twice and comparing, 2026-12-01).
- **Problem caught on the first run:** with "order last season's average sold", 39 of 53 stand-items sold out every game, because sales can never exceed the order, so each season's orders shrank. Fixed by adding the cushion and sellout bump. The first files were deleted before anything used them.
- Result: 9–37 sellouts per game before 2024, 50 in 2024 (orders were based on the smaller pre-ACC crowds), and longer lines in 2024–25 because staff were planned the same way. That is the problem the proposal describes.

## D12: Test on two held-out 2025 games, not 2026 games  (2026-12-01, Rinor & Jayden)
- Options: (1) 2026 home games with attendance looked up in box scores; (2) 2026 games once CollegeFootballData adds attendance (none yet on 2026-12-01: all 7 games listed, attendance blank); (3) replay held-out 2025 games as if it were the week before.
- Choice: (3), with a 2026 game as an optional third run if we find its attendance.
- Why: all the data for 2025 exists now; a held-out game can be scored (our plan against what happened and against the old manager's order and staffing), which the proposal's goals and the grading ("Checking the results", "Business value") ask for; no waiting on a data source with the deadline close.
- How "held out" works: each run uses a cut-off date, so the agents see only games before the game being planned. Nothing is deleted.
- Games: East Texas A&M (Sat 30 Aug 2025, 8 pm night game, FCS, warm: 77°F at kickoff, feels like 84°F) and Miami (Sat 1 Nov 2025, 11 am, big ACC opponent, cool: 58°F): different conditions, so the plans should differ. (We first called the ETAMU game "late-summer heat"; the real weather shows a warm night, not a hot one.)
- Weather forecast error: decided in D13.

## D13: The game-week input file and its weather forecast  (2026-12-01, Rinor & Jayden)
- The input to `/plan-game` is `data/raw/game_week_<date>_<opponent>.csv`, made by `generator/make_game_week.py`: one row with only what the manager knows a week ahead: date, kickoff, opponent, conference/division, ACC season, special event, and a weather forecast made 7 days out. No attendance or results.
- Options for the forecast: the actual weather (easy, but a perfect forecast makes the test easier than real life); actual weather + realistic error.
- Choice: actual weather + realistic random error on temperature, wind and the rain call. Fixed seed, so the same file every time. The error sizes are in `generator/hidden_assumptions.md` (section 1), hidden from the agents (D20).
- Why: the plan should be tested on what the manager could really know a week ahead.
- Evidence: the forecasts in the game-week files (ETAMU 77°F, feels like 83°F; Miami 62°F, feels like 70°F) next to
  the actual game-day weather: `generator/hidden_assumptions.md`, section 1. The actual weather stays there because
  it is the future the planning agents must not see.

## D14: Miami 2025 is Homecoming, but the model cannot measure Homecoming  (2026-12-01, Rinor & Jayden)
- Fact from us: Miami (1 Nov 2025) was Homecoming; East Texas A&M was a normal game. The Miami game-week file was rebuilt with `special_event = Homecoming` before anything used it.
- Problem: no past game in our data is marked as Homecoming, so neither the forecast nor the food model can learn its effect.
- Choice: the event is shown to the forecast agent and the manager, and the checker always warns about it (F4), but no agent may adjust for it on a guess (agent instructions). If the manager wants a Homecoming buffer, she asks for it, and it is logged with her reason.
- This is one of the dashboard's "what the data cannot tell you" lines.

## D15: How the plans are calculated  (2026-12-01, reviewed by Rinor & Jayden)
- **Decided (sellout vs waste):** we keep the cost-based rule for hot food and accept about a 30% chance a hot item sells out at a stand, in exchange for less waste. Most of those sellouts come late, so the expected lost sales are small (East Texas A&M: Value Stand 101 hot dogs, expected demand 1,205, expected sold 1,167, so about 38 hot dogs short).
Scripts do every calculation; agents run them, explain them, and may adjust within limits with a written reason. Settings live in `planning_config.json`.
- **Forecast** (`scripts/forecast.py`): ridge regression on 63 past games (ACC season, FCS, conference, rival, early/night kickoff, heat, cold, rain, last season's average) for reported attendance, and a second one for the show rate (scanned ÷ reported). Backtest on the 2 seasons before each game, against the proposal's baseline (last season's average for the same game type). ETAMU: 3,238 fans average error vs 6,569 for the baseline; Miami: 3,509 vs 6,982.
- **Sold-out demand:** when an item sold out, sales understate demand, so demand = sold × (300 min open ÷ minutes until sellout).
- **Food order size (newsvendor rule):** perishable food is ordered to the level where the chance of selling the last unit = (price − cost) ÷ price (food costs estimated at 30–35% of price), which accepts about a 30% chance a hot item sells out at a stand. Items that keep (drinks, snacks, beer) are ordered to a 95% chance of not selling out. **Question for us:** is a ~30% sellout chance per stand on hot food acceptable, or do we value happy fans more (raise the service level)?
- **Staffing:** workers = expected transactions ÷ the most transactions per worker that kept the peak line ≤ 10 minutes at that stand in the past.
- **Checker rules** (`scripts/check_plan.py`): sellout chance > 35%, an order > 2× the most ever demanded, a staff plan out of date with the food plan, an expected wait over target, no order for an item a stand sells. Warnings to the manager: a wide forecast range, items per fan outside the past range, waste > 10% of cost, labor per fan above the past range, anything the model cannot measure.
- **Agent limits:** adjustments between ×0.67 and ×1.5, each with a 10+ character reason; anything bigger is the manager's call.

## D16: Scoring and the dashboard  (2026-12-01, Claude proposed; reviewed and agreed by Rinor & Jayden 2026-12-02)
- **Scoring** (`generator/score_plan.py`): both our plan and the old manager's real order and staffing for the same game face the same true demand. Lives in `generator/` because it uses hidden truth; runs only after the decision, so the score cannot shape the plan.
- **Dashboard** (`app/app.py`, Streamlit): the first page shows the decision first (fans expected, items to order, workers, longest line, approval status), then a stand-by-stand table, the checker's notes, "what this plan cannot tell you", and the data date. Other pages: forecast, food order, staffing, approval (a person can approve there too, using the same checks as `approve_plan.py`), and results.
- Decided plans are read from the database (so the cloud version can work from the class database); plans waiting for approval are read from `work/runs/`.

## D17: Test-run finding: our staffing costs about twice the old way  (2026-12-01, decided by Rinor & Jayden: option a)
- **Decision: (a)** keep the 10-minute line target and the current staff rule, and present the trade-off honestly: far shorter lines and fewer sellouts, for about the same money after food, waste and labor. The proposal goal "staff cost per fan goes down" is reported as not met, with the reason.
Scoring the script-only test runs (`work/tests/dev_runs/`, not the official runs) against what happened:

| | ETAMU ours | ETAMU old | Miami ours | Miami old |
|---|---|---|---|---|
| Stand-items sold out | 4 | 27 | 6 | 16 |
| Sales lost to sellouts | $846 | $28,165 | $1,004 | $11,541 |
| Food thrown out | $4,303 | $1,473 | $2,930 | $6,373 |
| Average line | 4.3 min | 16.6 min | 3.8 min | 15.7 min |
| Labor per fan | $1.24 | $0.62 | $0.99 | $0.59 |
| Revenue − food − waste − labor | $214,578 | $213,906 | $179,971 | $180,112 |

- Forecast: fans in seats inside the 80% range both times (ETAMU −1,566; Miami −1,498: both a little low).
- The proposal's goal "staff cost per fan goes down while line times stay under target" is **not met**: lines are far shorter, but staff cost doubles, so the money nets out about even.
- Why: the staff rule uses the 90th percentile of past purchases per worker *when the line stayed under 10 min*. The old manager rarely ran stands that efficiently, so our rule is cautious.
- Options: (a) keep it and present the trade-off honestly (shorter lines and fewer sellouts for about the same net); (b) let the target wait rise (e.g. 15 min) to cut staff; (c) use a less cautious percentile. To decide before the official runs.

---

## Times we overruled or corrected an agent
(Needed for the presentation and report section 6. Note the date, what the agent did, how we caught it, the fix.)

**We overruled an agent**

1. **Homecoming buffer: the manager overruled the forecast agent's "no adjustment"** (Miami, 1 Dec, Jayden).
   - What the agent did: the forecast agent made no change for Homecoming. Its reason was that past misses "do not all
     lean the same way" (`02_forecast_notes.md`). The food and staff agents planned for 27,329 fans.
   - How we caught it: checker warnings W1 and W2 (round 1). The model was low on 10 of 11 backtest games, and EAST,
     WEST and V101 had almost no slack. Homecoming is not in any model.
   - What we did: added standby workers (EAST 67, WEST 68, V101 39). After W5 we also added ×1.10 on all food. Both
     went through `--min-workers` / `--adjust` with a written reason (`log.md`, 17:04 and 17:06).
   - How it turned out: actual fans were 28,827, 5.5% above the forecast. There were 0 stands over 10 minutes and
     2 sellouts, but net was about $5,200 lower than the unbuffered test run (D18, `07_score.md`).
     So the agent's number was closer than our buffer assumed. Say this honestly.

**An agent made a mistake and we (or the checker) caught it**

2. **The staff agent left old numbers in its notes** (Miami, checker round 2, conflict R1).
   - After the buffer, the summary still said "275 workers, $28,600, no manual adjustments". The CSV had 292 workers
     and $30,368.
   - Caught by the checker agent, not the rule-check script (`check_plan.py` passed). Sent back to the staff
     agent and fixed before round 3 (`05_check_round2_review.md`).
3. **The food agent miscounted sellout risks in its notes** (Miami, checker round 3, conflict R2).
   - The notes said 16 stand-items were above a 25% sellout chance. After the ×1.10 re-run the CSV had 15.
   - Caught by the checker. Still open at the 3-round cap, so it went to the manager. Jayden approved, noting it was
     the notes only and the CSV was correct (`05_check_round3_review.md`, approval note in `log.md` 17:09).
4. **Claude (main session) added up the buffer wrong** (Miami, 1 Dec).
   - It proposed "+14 workers, +$1,456". The script gave +17 workers (6+7+4) and +$1,768.
   - Caught by comparing the proposal with the script's output (who noticed was not recorded). The script's numbers were
     used. This is why CLAUDE.md rule 7 says numbers come from scripts, not the agent's head (D18).
5. **The forecast agent's reasoning used only part of the evidence** (Miami, checker W1, rounds 1–3).
   - It cited 2 games (Syracuse −929, Stanford +4,253) to say misses "do not all lean the same way". Across all 11
     backtest games the model was low on 10.
   - Caught by the checker. The notes were never corrected; W1 was still open at approval. The buffer in item 1
     covered it in practice.

**Claude built something wrong and testing caught it**

6. **The first generated sales history was broken** (D11).
   - With "order last season's average sold", 39 of 53 stand-items sold out every game, and orders shrank every season.
   - Caught on the first generator run, from its sellout counts (who noticed was not recorded). Fixed in the generator; the first files
     were deleted before anything used them.
7. **The dashboard dropped the checker agent's conflicts** (D19).
   - Two approved runs showed only the rule-check script's findings. Open conflict R2 and the ACC-effect warning
     never reached the manager's screen, which breaks rule 8.
   - Caught by the Chrome DevTools MCP test (`work/tests/dashboard_test_2026-12-01.md`). Fixed in `app/app.py`, with
     before and after screenshots.
8. **Hidden assumptions were in a file the agents could open** (D20).
   - `work/how_the_numbers_work.md` described the sales formula and the actual weather, against rule 3. Claude had
     also copied two hidden values into D3.
   - Claude spotted it while writing D3's evidence. Moved to `generator/hidden_assumptions.md`; D11 and D13
     reworded. We cannot prove no agent read the old file.

**Rules we corrected after checking real data**

9. **First draft of rule 2 would have stopped every run** (D8, Jayden).
   - The draft stopped on reported attendance above 33,200. The first real pull had 7 games above that (max 35,569).
   - Changed to flag 33,200–40,000 and stop only above 40,000 (who wrote the first draft was not recorded).

**We corrected Claude with what we knew about the games**

10. **Claude wanted to remove the Miami 2025 game as bad data; it was Homecoming** (set-up, 1 Dec; see D26).
   - What Claude did: while setting up the project, Claude treated Miami (1 Nov 2025) as incorrect data and was going
     to remove the game completely. Its reported attendance, 35,074, is above the 33,200 seats.
   - How we caught it: we knew the game. It was SMU's Homecoming, and reported attendance counts tickets, which can
     exceed seats. We told Claude it was wrong.
   - What we did: kept the game, flagged and not removed (`data/clean/data_flags.csv`: "Reported 35,074 > 33,200 seats.
     Kept: counts tickets, not seats."); rule 2 now flags 33,200–40,000 (D8); the Miami game-week file was rebuilt with
     `special_event = Homecoming` (D14). Miami then became one of our two test games.

*For the presentation, the strongest pair is probably #1 (we overruled an agent, with the outcome scored) and #7
(a mistake an agent-built part made, caught by the MCP server). Each of you could take one.*

## D18: Miami 2025 staffing buffer for Homecoming  (2026-12-01, Jayden, manager)
- The checker passed round 1 but warned that EAST, WEST and V101 had almost no slack, the forecast tends to come in low, and Homecoming is not in the model.
- **Decided:** add standby workers sized for a crowd about 10% above the forecast: EAST 61→67, WEST 61→68, V101 35→39 (+17 workers, +$1,768; labor per fan $1.05→$1.11). Done by the staff agent through `--min-workers` with a written reason; checker round 2 re-run after the change.
- Note: when proposing the option, Claude said "+14 workers, +$1,456". The real figure is +17 / +$1,768 (6+7+4), so the proposal was added up wrong. The script's numbers are the ones that count.
- **Then (same day, after checker round 2, warning W5):** Jayden also asked for **+10% on every food item** (`food_plan.py --adjust ITEM=1.10`) so the food matches the staff buffer. Order 55,010 → 60,510 units, cost $95,016 → $104,527. The script raises *expected demand*, not just the order, so the plan's revenue ($320,646) and waste ($3,407) assume the extra 10% of fans come.
- Because demand went up 10%, the staff script re-sized every stand on its own (292 → 305 workers, $31,720, $1.16 per fan). The manager's EAST/WEST/V101 overrides now equal or fall below the script's own counts, so the plan is sized for a crowd ~10% above forecast at **every** stand, with no extra buffer on top. Worst expected wait (at +10% demand) is V101 at 9.8 min.
- Script note: `staff_plan.py` logs "raised to" for a `--min-workers` override even when it changed nothing. Cosmetic; the CSV/JSON hold the real counts.
- **Result (scored after approval):** actual fans 28,827, 5.5% above the forecast (about half the buffer). 0 stands over 10 min, 2 sellouts, but net $174,736 vs $180,112 for the old manager and $179,971 for the unbuffered test run. The buffer bought shorter lines and fewer sellouts for about $5,200.

## D19: Show the checker agent's own findings on the dashboard  (2026-12-01, found by the Chrome DevTools MCP test; Jayden chose the fixes)
- Found: the dashboard showed only the rule-check script's findings (`05_check_roundN.json`, table `plan_findings`). The checker
  agent's conflicts and warnings are written only to `05_check_roundN_review.md`, so they never reached the manager's screen.
  Miami: the yellow box said "See the list below", but open conflict R2 was not in the list, which breaks CLAUDE.md rule 8.
  East Texas A&M: the ACC-effect warning that Jayden approved against was not shown at all.
- How we caught it: the Chrome DevTools MCP test of the dashboard (`work/tests/dashboard_test_2026-12-01.md`), comparing the
  page text with the run folder. Two whole runs had passed without anyone noticing.
- Options: (a) have `approve_plan.py` copy the agent's findings into the database; (b) have the dashboard read the final
  review file from the run folder; (c) leave it and tell the manager to read the run folder.
- Choice: (b). The plan page and the Approve page now list open conflicts (red), then the checker's warnings with a
  "Why the checker raised these" expander, then the rule check. The review text is shown as data and never acted on (rule 1).
  The yellow box now says "left open … when this plan was approved" instead of "before approving" on a decided plan.
- Why: no change to the approval script or the database, and it works for the runs already approved. Trade-off: the dashboard
  needs `work/runs/` next to it. That is fine locally, and the run logs go to GitHub for the delivery anyway. If we do the
  cloud bonus, revisit (a).
- Same change, smaller fixes chosen at the same time: crowd chart y-axis labels were clipped and the x-axis showed
  "October / April" with no years (now one slot per season, "Fans in seats" axis); the longest line showed "10 min" against a
  "under 10 min" target when it was really 9.8 (now one decimal and "0.2 min to spare"); the order sheet showed 0 for items a
  stand does not sell (now "—"); the raw codes `FLAGGED_FOR_MANAGER` and `special_event` are shown in plain words (display only;
  stored data unchanged); long item and stand names are no longer cut off in the charts.
- Evidence: before/after screenshots in `work/screenshots/design_changes/`; `python work/tests/test_dashboard.py` all 6 pages ok after the change.

## D20: Hidden assumptions moved into `generator/`  (2026-12-01, Jayden)
- Found: `work/how_the_numbers_work.md` listed the generator's hidden assumptions (show-rate effects, units per fan,
  condition effects, queue settings, the old manager's habits) and each game's actual weather. Rule 3 says the planning
  agents never read anything that describes the sales formula, but the agent files only forbade `generator/`, `data/`
  and the database, so nothing stopped an agent from opening this file. The file was written at 16:38, before both
  official runs (16:52 and 17:00). The run logs do not record every file an agent read, so we cannot prove no agent
  opened it. Claude spotted it while filling in the evidence for D3.
- Options: (a) move the hidden parts into `generator/`, which the agents are already told never to open;
  (b) add the file to each agent's "never open" list; (c) leave it.
- Choice: (a). New file `generator/hidden_assumptions.md` (section 1: forecast weather vs actual; section 2: the
  generator's assumptions; section 3: learned vs hidden show-rate effects, the evidence for D3).
  `work/how_the_numbers_work.md` keeps everything the agents may know and points to the new file.
- Why: one rule ("never open `generator/`") instead of a growing list of exceptions, and the agents already follow it.
- Same day: Claude had also put two hidden show-rate values into the D3 evidence; they were moved too.
- Then (same day, Jayden): D11 and D13 also described hidden things (the show-rate range and what moves it, the old
  manager's ordering rule, the forecast error sizes, each game's actual weather), and decisions.md is not off-limits
  to the agents. Reworded both to point to `generator/hidden_assumptions.md`; the details already sit there.

## D21: Both of us ran the official runs together  (2026-12-01, Rinor & Jayden)
- Fact (from us): Rinor and Jayden worked side by side on the same laptop, in the same Claude Code sessions, for both official runs
  (East Texas A&M and Miami), the dashboard test and the fixes that followed. Jayden typed the approvals, so both
  run logs say "By: Jayden".
- Options: change one run's approver to Rinor; leave the records as they are and add a dated note.
- Choice: leave the records and add a note. Each run log has a note at the end that says it was added after the run.
- Why: the logs record who did what at the time. Changing a name afterwards would make them say something that did
  not happen.

## D22: Cloud bonus set-up  (2026-12-02, Jayden)
- Options for the repository: public (the guide's default) or private (app private too; invite the instructor).
  Choice: **public**. Code and generated data can be public; passwords and keys stay in `.env` and
  `.streamlit/secrets.toml`, both in `.gitignore`, and in Streamlit Cloud's Secrets settings.
- Options for approval in the online app: keep the Approve page working, or make it view-only.
  Choice: **view-only online**. An approval there would write only to a temporary copy on Streamlit's server,
  not to our records. The manager approves on the planning laptop; then `scripts/sync_to_cloud.py` copies the local
  database to the class database. It only shows the plan unless run with `--yes`, given after a person says yes (rule 4).
- The dashboard reads the class database when `.streamlit/secrets.toml` holds all five `DB_` values, and the local
  `db/gameday.db` otherwise, so the Stage 1 version keeps working. One connection pool per app (`st.cache_resource`),
  at most 2 connections, because the class server is shared.
- The workflow scripts still write to the local SQLite database; the cloud gets a copy after approval.
- Result (2026-12-02): live at https://group8-dashboard.streamlit.app/, reading the class database. The copy first
  failed (the class server requires a primary key on every table); fixed by adding a row-number key `_row`.
  Checked signed out with the Chrome DevTools MCP server: all 6 pages, Miami figures match the run
  (`work/screenshots/cloud_app_2026-12-02.png`). Commits use a GitHub noreply address, so no personal email is public.

## D23: Outside user test, and moving the game picker  (2026-12-02, Jayden)
- Test: a friend outside the team used the cloud link (https://group8-dashboard.streamlit.app/) with no help.
  They could easily say how much food to order and how many workers to schedule for each game. The one confusing
  part was getting around the app, especially switching between games.
- Cause in the code: the "Game" dropdown sat in the sidebar, away from the page it controls, and the Approve and
  "How did it do?" pages have no picker, so the chosen game could change back to the newest one when moving between pages.
- Options: leave it and explain it in the report; put the game on its own page; or move the picker onto the page
  and keep the choice. Choice: **move it**. "Which game?" now sits at the top of each plan page, the chosen game is
  kept (by run id) on every page, the sidebar opens by default, and it has a three-step "How to use this" note.
- Checked: `work/tests/test_dashboard.py` (all 6 pages load), and picking East Texas A&M then opening Food order and
  Staffing still shows East Texas A&M. After the push, the same check in the live cloud app with the Chrome DevTools MCP
  server (East Texas A&M → Food order → Approve → plan page: still East Texas A&M); new screenshot
  `work/screenshots/design_changes/nav_fix_plan_miami_cloud.png`. The friend's feedback was general ("navigation"), so we did not test the
  fix with them again.

## D24: Fold the checker notes on plans already decided  (2026-12-02, Jayden)
- Problem: the Miami plan page (approved) opened with a yellow "conflict left open" box, then a red "Open conflict" box
  and seven warnings in the middle of the page. They looked like errors in a plan that was already approved, and most of
  them are about the agents' notes files (R2 is a miscount in the food notes; W8 is a blank column), not the numbers.
- Options: (a) delete the checker items from the page; (b) delete only the "record-keeping" ones; (c) keep them all but
  fold them away once the plan is decided.
- Choice: **(c)**. (a) would break CLAUDE.md rule 8 (conflicts left after round 3 go to the manager) and undo D19.
  (b) needs a rule for which checker items "matter", which would be our judgment overriding the checker's.
  Folding keeps the full record one click away and removes the alarm from a plan the manager has already decided.
- What changed (`app/app.py`, display only; the run files and database are unchanged): on an approved or rejected plan the
  yellow box becomes a one-line note under the approval, and the conflicts, warnings and rule check go into one closed
  section, "Checker notes: 1 open conflict, 7 warnings, reviewed before this plan was approved", below "What this plan
  cannot tell you". A plan still waiting for approval shows everything in full, as before.
- Checked: `work/tests/test_dashboard.py` all 6 pages ok; on Miami, no red or yellow boxes remain and the closed section
  lists all 8 items.

## D25: No red "error" boxes on the dashboard  (2026-12-02, Jayden)
- Problem: the checker's open conflict (e.g. Miami R2, a miscount in the food notes) was shown in a red error box,
  which looks like the app is broken. The same red style was used for rule-check conflicts and rejected plans.
- Choice: show them in a neutral blue box instead. The text is unchanged and still reaches the manager
  (CLAUDE.md rule 8); only the alarm styling is gone. An approval that fails on the local Approve page now shows a
  yellow note instead of red. No message was removed.
- Checked: no `st.error` left in `app/app.py`; `work/tests/test_dashboard.py` all 6 pages ok; on the plan, Food order
  and Staffing pages, no red box for either game.

## D26: Keep the Miami 2025 game; it was Homecoming, not bad data  (2026-12-01; recorded 2026-12-02 from Jayden's account, Rinor & Jayden)
- What happened: while we were setting up the project, Claude thought the Miami 2025 game (1 Nov 2025) was incorrect
  data and was going to remove it completely. Its reported attendance, 35,074, is above Ford Stadium's 33,200 seats,
  and it was higher than the games around it.
- How we caught it: we knew the game. It was SMU's Homecoming, which draws a bigger crowd, and reported attendance
  counts tickets, not seats, so it can be above capacity. We told Claude it was wrong.
- Options: (a) remove the game as bad data; (b) keep it and flag it.
- Choice: **(b)**. The game is real, and removing it would have thrown away one of the biggest crowds in the data
  and our Homecoming test game.
- What changed because of it:
  - The game is kept and flagged, not removed (`data/clean/data_flags.csv`: "Reported 35,074 > 33,200 seats. Kept:
    counts tickets, not seats.").
  - Attendance between 33,200 and 40,000 is flagged, not stopped (D8, CLAUDE.md rule 2).
  - The Miami game-week file was rebuilt with `special_event = Homecoming` before anything used it (D14), and the
    dashboard and checker say Homecoming is not in any model.
  - Miami became one of our two held-out test games (D12), and the run where we overruled the forecast agent
    (D18; "Times we overruled or corrected an agent", item 1).
- Evidence: D8, D14, the Miami line in `data/clean/data_flags.csv`. Note: the original conversation with Claude is not
  in the run logs; this entry records our account of it, written on 2 Dec.
