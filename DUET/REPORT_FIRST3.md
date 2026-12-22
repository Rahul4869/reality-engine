REPORT FIRST3 - THE FIRST THREE SHORTS BY HIS OWN LOOK (22 Dec 2026). Branch desk/first3-22dec, cut from desk/longstop-22dec e950cc1 (PR 44 open, CHECKED).
A FALL-BACK: written and tested, OFF (cell FIRST3_BY_LOOK, core.py:1935, ships FALSE), not merged. Merge it only if the stills proof FAILS; drop it if it passes.

WHAT WORKS NOW THAT DID NOT (cell TRUE, stills proof failed and never passed, film judge calibrated for form D, under 3 films tapped)
- A form-D Short may START: publicdoor.py:441 may_start; live callers manage.py:530, shorts2.py:1996 and 2033. CHECKED (shorts2.run driven to its first step).
- It is JUDGED in full: publicdoor.py:547 sweep, filmjudge.py:1160; its pass is marked stills_unproven (filmjudge.py:1224). CHECKED
- His card asks for HIS look, no clock, no default (touches.py:311, called by specials.py:504). His Good (specials.py:580) writes first3_tap before anything is sent (touches.py:325). CHECKED
- The door lets it out only with its own stills answer a pass AND his tap among the first 3 (publicdoor.py:257-261, rule _first3_no 404). One PASS row shuts the road for ever. CHECKED
- In the maker's job and the tick's judge job (manage.py:422 and 556, cli.py:304 and 308) the same question: judgejob.py:29, THE LAST COMMIT. CHECKED

EVERY CALLER OF publicdoor.verdict() (an AST test lists them; a new caller turns it red). A marked pass is answered "stills_unproven", never "pass". CHECKED
- publicdoor.py:257 may_go_public: asks the tap. 304 sweep_private: == "pass" is false, a long film so marked is taken private. 399 _first3_full: only "fail" frees a place.
- 417 first3_good: writes the tap. 515 and 519 waiting: == "void" is false, a judged film is not judged again. release.py:645 _door: only "fail" is held as a fail.
- Reads the raw row, not verdict(): dash.py:285, a count on his page, no release.

TESTS: tests/test_first3_his_look.py 42: on the unchanged base 40 red, 2 green (guards that must hold before and after: an ordinary pass stays ordinary; the hash did not move); now 42 green.
tests/test_first3_judgejob.py 2: red, then green. 27 deliberate breakages of the safety lines, one at a time: every one turned a test red. MEASURED
Cell FALSE = byte for byte: tests/first3_grid.py holds 48 answers recorded on e950cc1; with FALSE all 48 are equal, with TRUE exactly one differs (judge pass, proof fail). MEASURED
version() before = after: filmjudge 6c6385c10ac3, stillsproof 6531934f93dd, topicgate fd6dc0647683. MEASURED
THE WHOLE SUITE once, in 4 parts on the builder's machine (not GitHub): 6,951 passed, 4 failed. Rehearsal green (exit 0), Plan Guard green, gen_docs no diff left. MEASURED
- 2 fail the same on the unchanged base here (drawing on this machine): test_onepr_g s1 name mark, test_job3_short_formats format B. 1 was my scratch folder's name (test_integration); it passes in the repo.
- 1 is real: test_v12_floor's rule for test files (no tmp_path_factory, no monkeypatch.context). My file is mended. PR 0's OWN tests/test_judge_here.py still breaks it: PR 0's checks will be RED until it is mended.
- The 39 files that touch the door ran before PR 0 was put under the last line; PR 0's own two files and both first3 files ran again after it (green).

DECIDED HERE (the papers are silent or shorter)
- About 80 lines in publicdoor.py, not 20: the rule, the count, the door's no and his Good are four small functions, each with its own test. Matrix row added.
- Switching the cell back to FALSE also stops a film that waits or is tapped: keep it TRUE until those films are out, also after a PASS.
- With SHORT_EYE_ON or TWO_SCREENS_ON FALSE no Short starts on this road: no card could ask him. A fail row of a proof run that was stopped (money, no answer) counts as a FAIL.
- "Read fresh at the door": a read may be up to a minute old. Safe: the rows only grow and a tap's own write is read again, so a 4th can never look like a 3rd. CHECKED in core.py

NOT DONE, NOT CHECKED, AND WHAT TO KNOW BEFORE MERGING
- NOT CHECKED: a real Sheet, real WhatsApp buttons, a real upload, a real judge. No paid call, no key read, no workflow started.
- A tap before the judge's verdict uses up one of the 3 even if the judge then says no. A marked film that reaches the door untapped by another road is kept for good, not asked again.
- dash.py:249 would still say "Nothing new is made or posted until it is" while this road is open: untrue then, not in the table, not touched. Locks L1, L3, S1, S3, D1 of the design are open.
- The commit under the last one is PR 0 (ac41540), cherry-picked: needed by the last line. If PR 0 is not in main, drop the last commit and that one; the rest stands alone.
- FILES OTHERS TOUCH: publicdoor.py (PR 44, the long judge), filmjudge.py, touches.py, core.py, judgejob.py, docs/CURRENT/SYSTEM.md (generated) and ENFORCEMENT_MATRIX.md.
