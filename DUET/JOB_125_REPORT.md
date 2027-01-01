# Job 125 report: no rupee twice, none for a small fault, a stop that always stops (1 Jan 2027, 14:50 UTC)
Base desk/last-2jan b648e62. Branch duet/job125-money. Tests: tests/test_job125.py (point 1), test_job125_pA.py (2, 4), test_job125_pB.py (3, 6), test_job125_pC.py (5, 7, 8).
Four test files, not one: the points were built side by side; each file stands alone. 41 new tests: 36 red on base, all green; 5 are guards (green on both).
Commits are one per group of points (2+4, 3+6, 5+7+8, 1), not one per point.

1. A look with no answer on "same being" is asked ONCE more; still none = the painting is kept, note "unlooked"; only "not the same" buys again.
   paintbuy.py:1695-1696 (second look passes the same money stop, _pays). Tests test_1_*: red on base 2 of 3 (the third is a guard), green.
   The sweep of paintfilm, comicfilm, voiceheard, scenecut, lookfirst, besidehit, filmjudge (read, not mended): no other place buys, draws or voices again on no answer.
   Near it, NOT mended: scenecut.py:1311-1313 stranger_look reads a missing key as "cannot say" (lost): one more paid look, then the scene is closed; nothing painted.
   paintbuy.py:1723-1726 (love pair, no answer on "child") drops the painting for this visit by design (no child lets through); it is kept on disk, not bought again.
2. An unread all-in or push limit no longer lets the cap rise: the last limit read this month stands (memory and cell COST_SEEN_STATE); none read = lower of
   BUDGET_CEILING_INR and cells_most_inr(). governor.py:250 _allin_clamp, :261 _push_clamp, :276 _kept_limit. 4 tests red on base, green.
3. USD_INR zero, empty, unreadable, NaN, below 50 or above 250 reads as the last good rate, else the shipped 117, one WARN line a value a day. ONE place: core.S
   (core.py:2693-2704, _fx). A text read S("USD_INR") stays as typed. tests/test_k26_waits.py:52 now lifts core.FX_HIGH for its price-rise case. 11 red, green.
4. An undated Cost_Log row counts only in the month first seen, at its highest price (the larger of its rupees and its dollars at max(USD_INR, 117)); unreadable = that
   month's doors shut, no later month. core.py _spend_base, seen_month; unwatched.py:84-85 no longer tells the owner "nothing is bought" in later months. 3 red, green.
   Left: the film and line sums (core.cost_rows) pick rows by their date text, so an undated row counts in none of them; only the month's stop counts it.
5. lookfirst.places writes each paid lot of five at once (lookfirst.py:358 _write, :384); a paid correction question keeps its own key own|key|againN (:353). 2 red, green.
6a. The film's most for painted pages is priced at the dearest page it may buy (six, finer level), costguard.py:628-632. 1 red, green.
   COST a film: docs/MONTH_MONEY.md regenerated: the most of one long film rises Rs 1,743.97 -> 1,947.41 (pages line 501.96 -> 705.40). The usual figure is unchanged.
   This is an estimate, not a limit, but a tight month's gate now sees the higher, honest most.
6b. NOT a fault: a page of six exists only with the finer painter (paintpage.py:21-26 want()), which has no half price; costguard.py:684 then counts it whole. Guard test.
6c. A page of six in half-price mode gets its out mark (before_full) before the buy, as a single order: sellers.py:558. 1 red, green.
7. musicmade._buy keeps the paid piece: after a restart it is heard first (free) and kept if good; the file is only written over by the new one. musicmade.py:614-622, :635. 3 red, green.
8. A paid batch picture unreadable after 48 h is read once more by its id before the full-price buy (sellers.py:697-704; _stuck lives there, not in paintbuy). 1 red, green.

No limit raised, no new stop check. ONE new auto cell COST_SEEN_STATE (default empty; line in tests/data/standards.json): the only store that lasts between jobs.
Cells to set: none.
Checks: plan guard GREEN; python -m tools.gen_docs run (MONTH_MONEY.md changed, committed); tests/test_standards_29dec.py green.
Neighbour tests, each file alone, real packages, branch vs base: facesfill, itself, job67_dollars, k26_waits, k35_faults (1 F), lookfirst_31dec, lookfirst_seen_1jan (2 F),
paidlost, paintbuy, paintbuy2: identical counts on base (the reds are red on base). job61_month and v12_money pass the 5-minute limit on base and branch alike: not judged.
Earlier, with stand-in imports, about 300 more neighbour files were compared with base: no new red; 23 files (paintpage_1jan, falbill_1jan, v12_b10 among them) not run.
NOT proven without a real film: that a real look's silence now costs one look and no painting; the month's real limit reads; a real 48-hour batch read by its id.
