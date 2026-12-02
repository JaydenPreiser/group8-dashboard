# Hidden assumptions behind the generated data

HIDDEN FROM THE PLANNING AGENTS (CLAUDE.md rule 3). This file describes the sales formula and the game-day truth.
The agents must learn these effects from the records, as a real manager would. Only the main session and the team
read this file. Moved here from `work/how_the_numbers_work.md` on 2026-12-01 (decisions.md D20).

Code: `generator/generate_history.py` (sales, staffing, gate scans) and `generator/make_game_week.py` (the game-week file).

---

## 1. How the game-week file's weather forecast is made (`generator/make_game_week.py`, decisions.md D13)

| Value | East Texas A&M | Miami | How |
|---|---|---|---|
| Forecast temp at kickoff | 77°F (actual 76.5) | 62°F (actual 57.9) | Actual Open-Meteo weather + random error, standard deviation 4°F |
| Forecast "feels like" max | 83°F (actual 84.3) | 70°F (actual 67.1) | Same error plus a little extra (±1.5°F) |
| Rain chance | 24% | 16% | Both games were dry, so 0–30%; 15% chance the forecast would have called rain wrongly |
| Wind | 3 mph | 0 mph | Actual max wind 4.4 mph ± 3 mph error |

---

## 2. Assumptions behind the generated history (decisions.md D11)

These are **our estimates, not sourced facts**. They made the past sales, staffing and gate scans.

**Show rate** (share of ticketed fans who come in): base 80%. −4 pts for a kickoff before 1 pm, −4 pts if it feels 95°F+,
−5 pts for rain, −6 pts for an FCS opponent, +4 pts for TCU or North Texas, +3 pts in ACC seasons, +2 pts when
reported attendance is 95%+ of capacity, plus random noise (±2 pts). Kept between 60% and 95%.

**Units bought per fan in seats** (before conditions): hot dog 0.18, nachos 0.10, pretzel 0.08, popcorn 0.06, candy 0.04,
BBQ sandwich 0.05, tacos 0.04, ice pop 0.03, soda 0.30, water 0.30, sports drink 0.06, domestic beer 0.33,
premium beer 0.08. That is about $12 per fan at 2026 prices; SMU's own figures were not available.

**Conditions** ("heat" = each 10°F the feels-like temperature goes above 80°F; "cold" = each 10°F below 60°F):
- Heat: water +35%, sports drinks +40%, ice pops +80%, soda +15%, beer +10%, hot food −8% (per 10°F)
- Cold: hot food +15%, beer −10%, ice pops down
- Kickoff before 1 pm: beer −25%, hot food −15%. 6 pm or later: beer +15%, hot food +15%
- Rain: everything −10%, hot food +10%. Rival: beer +10%. ACC seasons: +5%

**Stands:** main concourse stands draw 2× a base stand, value stands 1.3× plus 40% extra for their lower prices,
the upper-deck stand (207) less when the stadium is not full.

**Operations:** stands open 300 minutes (90 before kickoff + about 3.5 h game); shifts 6.5 h; wage $16/h; 1.6 items
per purchase; one worker rings up about 55 purchases an hour; the busiest hour has 38% of a stand's purchases.
Line waits come from a simple queue formula: the busier each worker is, the longer the line.

**The old manager's habits (the baseline):** she orders last normal season's average sold for that stand and item,
+10%, plus up to 35% more for items that often sold out, ±12% guesswork; she staffs like last season ±10%.

---

## 3. Did the forecast learn the hidden effects? (evidence for decisions.md D3)

What `scripts/forecast.py` learned from the records (see `work/how_the_numbers_work.md`, section 3), next to the hidden values above:

| Show-rate effect | Learned from the records | Hidden value |
|---|---|---|
| FCS opponent | −5.7 pts | −6 pts |
| Kickoff before 1 pm | −3.8 pts | −4 pts |
| Rain | −5.8 pts | −5 pts |
| Rival (TCU, North Texas) | +4.1 pts | +4 pts |
| ACC season | +3.2 pts | +3 pts |

The learned effects are close to the hidden ones. That suggests the method works, because the model never saw this file.
