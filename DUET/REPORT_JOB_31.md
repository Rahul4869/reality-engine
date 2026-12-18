JOB 31: GREEN on 8ec7e10 (branch duet/judge-read-18dec, cut from origin/main 5ee56b8). Model: the newest and strongest this app offers the chat (Fable, tier above Opus); EFFORT: I cannot read my own setting from inside the chat - the owner sees it in the app; I cannot vouch it is the highest.
THE SHARED METER: I cannot read it. I held to my own stop (USD 40): one chat, no helper chats, no paid call.
WI_FAKE=1 throughout: no paid or live call, no workflow started, no pull request opened. Touched: whatifs/filmjudge.py, tests/test_s1j_model_half.py, tests/test_s1j_calibrate.py - nothing else.

WHAT IS TYPED (each test first, red quoted in its commit; one commit a task; pushed after each):
- F1 d956568 - _clean reads the FIRST WORD of opening_act and of every yes/no field ("Yes (a hand ...)", "partly - ...", "No."); a one-item list holding the dict is the dict; a score written "7", "7.5", "7/10", "7 out of 10" reads as its number; outside 0-10 still refuses. Red: 3 failed.
- F2 a2a1d88 - an unread answer leaves its shape (type, keys, the first 12 characters of each value, scrubbed BEFORE the cut; at most 16 keys, 1,000 characters) in the private line only; the public= line is unchanged. Red: 1 failed.
- F3 f606462 - three unread looks in a row stop the run: row "fail", why "the answers cannot be read (3 in a row)", what was spent on the row, nothing more paid (the test: the real look offline with an unreadable stand-in answer - 3 looks, not 66). Red: 2 failed.
- F4 8ec7e10 - a 403 on the address road is void "denied": never tried again, the film not read (its pair: "7 readable"). A 403 on a file of ours, and any other 4xx, stay "error". Red: 2 failed.

THE END GATE, run on 8ec7e10: the judge's own tests + test_v11_audit + test_s1j_workflow + test_duet20_f3_judged_word + test_v12_b10 = 222 passed (214 before this job + 8 new); plan_guard GREEN; gen_docs leaves no diff. NOT RUN: the whole suite and the rehearsal (the job's END names its gate; the Checks workflow runs them on the pull request).

FOUR CHOICES OF MINE THE DESK MAY OVERRULE (each is one line of code and one line of a test):
1. F3 "in a row": only an answer that WAS read starts the count again. A look void for another reason (denied, transport, error) neither counts nor starts it again - it says nothing about reading. Read to the letter, such a look would break the row; then a run of unread looks with a 403 between them is paid on.
2. F3 is weighed BEFORE the older stop "the first 3 looks by a road were void": three unread looks at the start now say "cannot be read", not "Google did not read that road".
3. F1: the form's own choices written back ("yes|partly|no ...", "yes/no") are NO answer - the first word alone would have read them as "yes".
4. F1: a score written true/false now refuses (it read as 1 or 0 before). A score with its reason after it ("7 (would watch)") still REFUSES: the task names four forms and I added none.

NOT PROVEN - READ THIS BEFORE THE NEXT PAID RUN:
- The cause is still INFERRED. No real answer was seen by me or kept by the run; F1 mends the three guesses and nothing shows that any of them is the true one.
- Still unread on purpose: JSON true/false in a yes/no field, the answer nested under another key, a list of two, text that is not JSON (that is void "error", its content not logged - an older ruling). If one of these is the cause, the next run stops after 3 looks and F2's line in Run_Log names it.
- version() does not move: the reading rules are not in its hash. No "pass" row exists under it, so nothing proven is put in doubt.
- The offline look now passes through the same reading as the real one (so F2 and F3 are tested on the real look); its steady answer is unchanged.
NOT CHANGED: the question text, the money stops, the clock stop, calibrate.yml, the gates, the bar, the set.
