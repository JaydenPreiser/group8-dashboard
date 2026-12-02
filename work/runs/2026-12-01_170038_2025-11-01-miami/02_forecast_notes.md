# Crowd forecast: Miami, 2025-11-01, 11:00 kickoff

**Expected fans in seats: 27,329** (80% range 22,472 to 32,186). That is 33,948 reported attendance x 80.5% show rate. History used: 61 games, 2015-09-04 to 2025-10-11.

**Biggest drivers**
- ACC opponent: +9,951 reported attendance, +3.9 pts show rate.
- Conference game: +1,479 attendance, -1.0 pt show rate.
- Early (11:00) kickoff: +1,314 attendance but -3.3 pts show rate.

**Sanity check:** Similar past games had 24,178 to 29,170 fans in seats. 27,329 falls inside that range.

**Backtest (11 games, 2024-2025):** model fans MAE 3,509 vs baseline 6,982. The model beats the baseline.

**Adjustment: none.** The model came in low on the 2024 ACC games (e.g. California -5,912 fans, Boston College -4,582), when there was no ACC history yet. On the 2025 similar games the misses go both ways: Syracuse -929, Stanford +4,253. Stanford is the closest match (11:00 kickoff), and there the model was too high. Because the misses do not all lean the same way, there is no basis for an adjustment.

**What the forecast cannot know:** This game is **Homecoming**. No past game in the data is marked as a special event, so the model cannot measure its effect. Any change for it is the manager's call and must be logged as an explicit adjustment.
