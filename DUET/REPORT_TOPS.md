# REPORT_TOPS - a deleted top Short no longer stops the channel (desk/judgetops-22dec, 22 Dec 2026)
Cut from desk/models-22dec (74dd6251). Nothing paid, no key, no workflow started, no pull request. Line numbers are this branch's.
**proof version()**, printed before = after: film judge `c04ef0628d56`, stills look `59b803e247a5`, topic gate `fd6dc0647683` (design look `4d220c34ea66`). CHECKED.

## What works now that did not
1. **The five tops** (new `whatifs/judgetops.py`). One free look a week, called by the tick at manage.py:529, says which are still public. The judge takes the first five public ones, then the spares (filmjudge.py:1195); one gone in the middle of a film: that pair alone is asked again beside the next, inside the same money stop (:1216). Fewer than five usable: nothing is started, said before the script (publicdoor.py:411), one card. The proof leaves a gone film out and says so in its row (:839). A look that fails changes nothing.
2. **The topic gate.** It stops no start any more (publicdoor.py may_start); without a judged pass for the model in use its word is advice (`topicgate.in_force`: shorts2.py:494, costguard.py:387). It joined `drift.PROOFS` (drift.py:519) and proves itself again, one run per model (`reproof._topic`, called at reproof.py:190 from the tick, manage.py:565; calibrate.yml mode `topic`). A run that ended for want of money or of titles is no longer a "fail" for ever.
3. **Names.** What a new Google model is for is read beside its price on Google's own page, not from its name (`drift.kind_of`, `_offer_av`, called drift.py:383; weekly manage.py:845). A picture or voice model of an unknown family gets its small test once and ONE card with its price; it replaces nothing untested. Before, it was dropped unseen or tested for money as a TEXT model. George: no voice cell is touched.
4. **The stills proof's bound: Rs 55 -> 100.** At 1.50 / 7.50 a million it needs Rs 96.40 and stops at the bound. The live cell moves once from 55; a figure typed by hand stays (`stillsproof.bounds_up`: reproof.py:180, stillsproof.py:270, manage.py:1020, :2424). Trap found: moved only inside the run, as 51 -> 55 was, the tick would have read 55 first and never started that run.

## Cells
New: `JUDGE_TOPS_ON` TRUE (FALSE = the set alone, as before), `JUDGE_TOPS_STATE` {} (auto), `STILLSCAP100_DONE` (auto). Changed: `STILLS_PROOF_MOST_INR` 100. Points 2 and 3 use `PROOF_SELF_ON` TRUE and `DRIFT_ON` TRUE. No other cap moved: proofs and tests stay inside the Rs 700 a month (film judge 600, stills now 100).

## The spares, in their order (data/judge_spares.json; each public on 22 Dec by YouTube's oEmbed address, CHECKED)
2FGshBIdFjs AfterMindClips 2,100,000 - LDnruaH2TjU KekLolFilms 754,000 - 96UvK3WLSJY blipstory 681,000 - _CZc2rhQwZw worldsupclose 511,000 - yqHUi3iHDEA ObservableZoom 478,608 - F52q3YmVZMg TheWhatIfAnimator 398,424 - ZLJ_6r2EztA AfterMindClips 230,000. Views are this project's own papers' figures, not read from YouTube's API (NOT CHECKED).

## Still open, for the desk
- **One of the set's six tops gone = the film judge cannot be proven on a NEW model** (6 of 6 is hashed; the run stops at Rs 0). The judge in use goes on. If Google also ends that model, no film goes public. INFERRED; mending it moves version() and needs a paid proof.
- A weaker spare is easier to beat, and no judge has looked at the spares beside our films: NOT CHECKED.
- The look asks only "public or not": a film blocked by age or country is not seen as gone.
- The topic gate's version() still does not name its model (it would move); its rows do.

## Tests, red first then green
test_judgetops_22dec 17, test_topicgate_advice_22dec 13, test_names_22dec 10, test_stillsbound_22dec 5. For points 2 to 4, 21 lines broken on purpose in a copy: 18 noticed, 3 tests sharpened, all noticed. 27 files of the last state together: 978 passed, 1 failed (below); 765 more on point 3's state, 849 on point 2's (some files in both). Older lines moved because the rule moved: the bound of 55 (job45, 51, 52, 55, reproof), the workflow's modes (job45, s1j_workflow), the topic gate's stop (s1e). Plan Guard GREEN. Rehearsal (WI_FAKE=1 WI_SMALL=1): GREEN, exit 0. All CHECKED.
- **Red and not mine**: test_v12_b10 `test_every_job_that_uploads_the_crash_record_names_where_it_is` (keepalive.yml, job keep, sets no WI_CRASH_FILE). It fails the same on desk/models-22dec; main has mended it already (d9bc86b3), and with main's file the test passes.

## Not checked, and what the papers had wrong
- NOT CHECKED: the live Sheet, the pipeline's own YouTube sign-in on the look, a real start of mode `topic`, any real model answer, the whole suite (GitHub runs it on a pull request).
- Papers: 0hZsdQiiGtc is StickManiaw's, so the six tops are of 3 channels. Claude's unknown families were covered by the models branch already.
- Others touch the same files: batch2(-now), first3, rehearse, losses, forever, motion, words, slate, moneyscreen (core, manage, shorts2, costguard, publicdoor, judgejob; first3 also filmjudge, losses also drift). A dry look (git merge-tree): this branch goes into today's main without a conflict; beside the others it was not tried.
