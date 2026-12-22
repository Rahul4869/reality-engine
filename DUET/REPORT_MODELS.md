# REPORT_MODELS - newer models are found, tested and taken by the pipeline itself (desk/models-22dec, 22 Dec 2026)
Nothing paid, no key, no workflow started, no pull request. Line numbers are this branch's.
**proof version()**, before = after (models in use unchanged): film judge `c04ef0628d56`, stills look `59b803e247a5`, topic gate `fd6dc0647683` (design look `4d220c34ea66`). CHECKED.

## What works now that did not
1. **New lines are offered by price.** `drift._offer` (called drift.py:377; weekly manage.py:845). Rule (`price_roles`): a model with neither word is a candidate of a role when its answer price lies between the models in use one role below and one above; no name list, because the makers' tiers and our bill both follow that price. Helium, Hydrogen -> gem_flash and gem_pro; Neon -> gem_pro; Carbon only while `plan_holds`. Prices are read free on the makers' pages (`page_price`, drift.py:942). All prices of the brief CONFIRMED there on 22 Dec. MEASURED offline with the live Sheet's rows: Helium is first in line for both roles.
2. **Dearer = must be better.** `drift.decide` (daily, manage.py:2301): the margin must be reached by looks won outright, and the month's plan must hold at the price of the day. Same price or lower: at least as good. A paid test is kept and never bought twice, so Helium is weighed again on 1 January without a new test.
3. **The proofs** (new `whatifs/reproof.py`; tick manage.py:562, every 30 min, never in a pause).
   (a) A newer model is proven BESIDE the judge (rows `..._cand`, read by no door); on a pass model and proof change together (`carry`, drift.py:1392) and go back together (:1414).
   (b) Maker stops serving it (off the list, or "not found": models.py:716): successor in, proof started once, one line to him; a fail tries one more, then one card.
   (c) Started by `builds.dispatch`, never beside another run, never when GitHub's run list cannot be read. calibrate.yml gained one optional input, `model`.
4. **Claude.** Sonnet 5.6 was already offered, priced and tested. Opus 5.6 was offered but NEVER tested: worst case Rs 256 against the Rs 150 cap. Mended without raising it: two shortest tasks, every call held to the cap, all four looks won or level (`canary_tasks`, drift.py:1308, :1333). Fable 8 / 40 by a one-time move (manage.py:1046, :2440); a figure he typed stays.

## Cells
New: `PROOF_SELF_ON` TRUE (FALSE = by hand, as before), `PROOF_AFTER_SHORTS` 5, `FABLE_PRICE_DONE` (auto). Changed default: `PRICE_FABLE_IN/OUT` 8 / 40. No cap raised.
**Most money a month: Rs 700** = `GROWTH_ALLOWANCE_INR`, all of it together: tests at most Rs 300 (`TEXT_CANARY_MONTH_INR`), proofs what is left, each inside its own bound (film judge Rs 600, stills Rs 55). A dearer model's running cost comes on top, only inside the plan's free money.

## For the desk to decide (I raised nothing)
- **The stills proof cannot be paid at 1.50 / 7.50**: it needs about Rs 96, its bound is Rs 55 (`STILLS_PROOF_MOST_INR`). From 1 January that is 3.8 Flash's own price too, so even a proof by hand stops at Rs 0. Until it is raised Helium cannot take gem_flash, and if 3.8 Flash is retired he gets the card and no Short is made. This is the one hole left in "never stops".
- **Shorts' own picture, clip and voice models are fixed ids** (`samplekinds.py:12`); nothing replaces them when a maker retires one. Outside this brief.
- The next Fable is not tested: even the short test is Rs 164 at worst. Fable serves extras only and falls to Opus by itself.

## 5. gem_image
Shorts do NOT buy with the old one: their Google pictures are already `gemini-nano-banana-3`. The old one is bought by long videos (episode.py:415, :518), the cast (living.py:111, sheets.py:106, :155, :272) and older specials (specials.py:376). What stops the switch: by design his tap on the card "Use the new one", and a price row for the new id. Not one line, so not touched. If the old one is retired it switches by itself only when that price is known.
## 6. Weekly line
None exists. The dashboard shows switches and roll-backs only (owner_view.py:150) and the film judge's line (dash.py:232). Not built; no new message beyond those of the brief.

## Tests, red first then green
`tests/test_models_22dec.py` 26, `tests/test_reproof.py` 34. 32 lines broken on purpose in a copy: all noticed. Older tests: 588 of 34 files green on the commit of point 4, 398 of 18 files (doors, judge; some in both) on the state of point 3; one older line that pinned the old behaviour was changed (test_v12_drift.py:239: the button "Test it anyway", which nothing read). REHEARSAL: GREEN, PLAN GUARD: GREEN, docs without a difference.
## Not checked, and what the papers had wrong
- NOT CHECKED: any real model answer, a real start of calibrate.yml, the live Sheet, the whole suite (GitHub runs it on a pull request).
- The topic gate's version() does not contain gem_pro's model: a move changes its judge unseen. Hashed, so left; a candidate must pass that gate too when it is in force.
- My own choices: a run without a row after 4 h, or refused twice at Rs 0, counts as failed; after the card a later model gets one proof in 28 days.
- Protected files touched: core, models, drift, manage, builds, filmjudge, stillsproof, topicgate, tools/repair.py (reproof.py joined the list). The base moved by one commit (d9bc86b3): merges without conflict, its test_k2_losses and test_judge_here pass on this code.
