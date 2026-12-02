# Dashboard test with Chrome DevTools MCP (2026-12-01)

Tool: Chrome DevTools MCP (`chrome-devtools-mcp` 1.14.0) driving its own Chrome window against
`streamlit run app/app.py` at http://localhost:8501. Tested as the user would: the SMU Hospitality
manager, whose question is "What do I order and how many workers do I schedule for this game?"
Nothing in the code was changed during this test.

## Results by question (from the MCP guide, Step 3)

| # | Question | Result |
|---|---|---|
| 1 | Does the first screen show the key figure or decision? | **Yes.** Fans in seats, items to order, workers, longest line and approval status are all above the fold at 1440 px. |
| 2 | Labels in the user's words? Date of the data shown? | **Yes,** with two exceptions: the approval note shows the raw code `FLAGGED_FOR_MANAGER`, and the checker note shows the field name `special_event`. The data date ("past games through …", "weather forecast made …") is in the footer of every plan page. |
| 3 | Click every page and filter. Anything break? | **Nothing crashed.** All 6 pages and both games load with no Python error on screen. |
| 4 | Phone width (390 px) | **Usable but cramped.** Metrics stack in one column; the game picker is hidden in the collapsed sidebar; the stand table shows only 3 of 6 columns without scrolling sideways. |
| 5 | Console errors and load time | **No errors from our code.** Page load about 0.5 s. Noise: Streamlit 404 health probes; Vega "Infinity" errors while charts first draw (charts then render fine). |

## Problems found (ordered by how much they matter to the manager)

1. **The checker agent's conflicts and warnings are not on the dashboard.** The page reads only the
   rule-check script's JSON (`05_check_roundN.json`). The checker agent's own findings live in
   `05_check_roundN_review.md` and never appear on the page:
   - Miami: the yellow box says "See the list below," but open conflict **R2** is not in the list.
     That breaks CLAUDE.md rule 8.
   - East Texas A&M: the ACC-effect warning that the manager read before approving is not shown.
2. **The yellow box still says "before approving" on an approved plan** (Miami).
3. **The crowd-forecast chart's y-axis is clipped** (")00" where it should read "30,000"). It has no axis
   title, and the x-axis shows only "October / April" with no years.
4. **"Longest expected line: 10 min" next to "Target: under 10 min"** looks like the target is missed.
   The real worst value is 9.8 min; the metric rounds it to a whole number.
5. **The food order sheet shows 0** for items a stand does not sell. That reads like "order none,"
   not "not sold here."
6. Phone width: the game picker is hidden and the stand table is cut off (see above).
7. Smaller: the bar labels "Domestic beer 16…" and "West Main Conce…" are cut off.

## Privacy note
Streamlit sends anonymous usage stats from the browser (`webhooks.fivetran.com`) by default.
To turn this off, set `browser.gatherUsageStats = false` in `.streamlit/config.toml`.

## Evidence
- `work/screenshots/2026-12-01_165258_2025-08-30-east-texas-a-m.png`
- `work/screenshots/2026-12-01_170038_2025-11-01-miami.png`
  These are the "before" screenshots for any design changes.
- Run logs: `### 2026-12-01 17:30 | 8 dashboard check (redone …)` in both run folders.

## What changed after this test (same day, Jayden chose A, B and C)
| Problem | Change | Before → after screenshot |
|---|---|---|
| 1, 2: checker agent's findings missing; "before approving" on an approved plan | Plan and Approve pages read the last `05_check_round<N>_review.md`: open conflicts in red, warnings with a "why" expander, then the rule check. Banner wording depends on the decision. | `design_changes/before_plan_miami.png` → `after_plan_miami.png`; `before_plan_east-texas-a-m.png` → `after_plan_east-texas-a-m.png` |
| 3: forecast chart axes | One slot per season with the year as the label, y-axis "Fans in seats" formatted 10,000 to 30,000, red bar = likely range | `before_forecast_miami.png` → `after_forecast_miami.png` |
| 4, 5, 7: rounding, zeros, codes, cut-off labels | "9.8 min · 0.2 min to spare"; "—" for items a stand does not sell; plain words for codes; full item/stand names | `before_food_miami.png` → `after_food_miami.png` |

Not changed yet: phone layout (problem 6).
Usage stats: turned off in `.streamlit/config.toml` (`gatherUsageStats = false`). After a restart, Chrome DevTools showed
only local requests (`/_stcore/health`, `/_stcore/host-config`, `favicon.png`) and no more calls to `webhooks.fivetran.com`.
Re-test: Chrome DevTools MCP on every page, both games; `python work/tests/test_dashboard.py` → all 6 pages ok.
The Vega "Infinity" console errors still appear while charts first draw. They were there before this change, and the charts render correctly afterward.
