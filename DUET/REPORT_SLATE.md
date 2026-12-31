SLATE BUILDER REPORT (22 Dec 2026) - branch desk/slate-22dec from main 844a592, Job 56's six commits and Job 57's four on top. Rs 0 spent, no workflow, no pull request.
MUST KNOW BEFORE RESUME: the cell SHORT_HOOK_BY_S still ships 3. At 3 s the offline voice HELD rows 1, 4 and 5 (hooks end at 3.55, 3.61, 3.33 s; MEASURED offline, real voice NOT CHECKED), and a row held twice is
 given up, with an alarm. At 3.6 s all five reach their pictures: 1, 2, 5 word for word, 3 and 4 a little shortened. So the beat builder's change 3 -> 3.6 must be in main BEFORE Resume. I did not touch that cell.
WHAT WORKS NOW (file:line under whatifs/ = the live caller; all CHECKED)
1 One title rule: formats.d_title_issues:783, called by slate_issues shorts2:524 (refuses) and form D's own check formats:817 (advice, never a hold).
2 Five rows in data/launch_slate.json, picked in order 1-5, once each, also after a failed try and a restart (_slate_topic shorts2:569, called by pick_topic:444). Rows 6, 7, 8 left out: the file has no place that is never picked.
3 New field "facts": reaches the writer's brief (formats:869). Corn = "moving corn" only, thundercloud = one pilot's own account, giant's leg = our own sum.
4 The mark sits on the first BEAT (shorts2._pin_slate), so no SAME OPENING, COUNT or THREE is asked (formats:805); the brief gets the sentence's own kind of opening (shorts2:2204).
5 A refused row, a given-up row and an unreadable file raise an alarm with the row and the reason, once (shorts2._slate_alarm:528, kind pipeline_stop, so his panel titles it "Production stopped").
6 Separate commit 192be05: sample step "stills" (samples:222), pictures only, own stop Rs 70 for all such runs together, inside the Rs 500 and the month's room; the man's kept sheet goes along, sha256 checked (samples:318).
  A row's kept_picture + kept_sha256 = frame 1 of its Short (shorts2:2295, 1718): not bought, not redrawn, its clip starts on its bytes. sample.yml needed no change. Purchases list: WI_FAKE=1 python tools/first_stills.py <id>
7, 8 New field "clothes": replaces the fixed clothes in every picture of the man, face and build stay (looks:123, shortab:294). The stills look gets only the Short's own pictures, no sheet and no clothes words
  (shorts2._stills_mend -> _stills_eye), so one suit in all should pass (INFERRED). Row 2 is in. STILLS_* untouched.
SWITCHES: none new. The slate runs only for a form-D Short; SHORT_SHARE_D ships 0 and the one-time stage-1 job sets it to 100 (Job 57's rule, unchanged).
FOUND ON THE WAY, FIXED (not in the papers)
- The free check before the voice counts words (7 allowed at today's cells) and would have held all five judged sentences; a marked sentence is now judged on the real voice only (shorthook:112). short_open is not loosened.
- The gate check "every scene shows the subject" would have held judged first pictures; the marked beat is exempt, all other scenes as before (shortab.story_report).
- Later rewrites and the opening retry could replace the judged title, picture or sentence. Now they stay; the sentence may only get shorter with every meaning word kept ("don't", "moving", "up"): shorts2:1019, 1948.
  The price of that: a sentence that cannot be shortened enough is a held Short, not a Short with another sentence.
TESTS: tests/test_slate_22dec.py (20) and tests/test_first_pictures.py (13), fake mode. Seen red first: all but three that only guard what already held (kept sheet refused in run 1; kept pictures of the shipped file; the
 judged-sentence and first-picture tests passed on the empty file, then went red with the rows in). Older tests changed: test_job57_slate (titles, fields), test_b3_variety (empty slate), test_m0_samples (looks is imported).
 WIDER (every test file that names a changed module; MEASURED): 4038 passed, 2 failed. Free offline rehearsal: GREEN. The 2 failures are NOT from this branch: the same two fail with the same errors on untouched main 844a592 here:
  test_onepr_g::test_s1_the_name_mark_shows_at_its_moments_above_the_labels_and_nothing_else_moves; test_job3_short_formats::test_a_made_short_of_format_b_counts_its_fifteen_scenes_fills_its_bar_and_passes_every_check_of_its_file.
  GitHub's Checks were green on main 2e11ff7 (CHECKED), so it is likely this machine, fonts or codecs (INFERRED, cause not looked for).
 version() before and after: film 6c6385c10ac3, stills 6531934f93dd, topic fd6dc0647683 - unchanged (CHECKED). Plan guard green, SYSTEM.md regenerated, two rows in ENFORCEMENT_MATRIX.md.
MAIN MOVED MEANWHILE to 2e11ff7 (pull request 54). Not merged here (rule). Tried in a throwaway folder: ONE conflict, docs/CURRENT/SYSTEM.md, which is generated (run python tools/gen_docs.py after the merge); then 272 related tests pass.
 There the stills version reads 08c469298573, with and without this branch: that change is pull request 54's, not mine.
NOT DONE / NOT CHECKED: no picture bought or approved; no real writer, voice, picture or look has seen these rows; the whole suite was not run in one go (hours on this machine), pull request Checks must do it.
- Row 2's picture words say "NOT his T-shirt and shorts" as the paper has them; picture makers can draw what they are told not to: look at that still first.
- An approved picture should have mean grey 82 or more (a test holds it); FIRST_MARGIN itself is the beat builder's.
WRONG IN THE PAPERS: Job 56 put NO title check in code, only brief words, so the one function was made here. "All pass on the live defaults" is not true for the 3.6 s hook limit: the default is still 3.
OTHERS ALSO TOUCH: formats.py, shorts2.py, shortab.py, shorthook.py, looks.py, docs/CURRENT/SYSTEM.md (generated: regenerate after a merge). Money and quality files (samples.py, looks.py) changed: say so in the pull request.
