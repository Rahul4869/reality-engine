DUET JOB 41 - G10: THE LONG VIDEO ANSWERS THE SHORT'S HOOK IN ITS FIRST 10 SECONDS (stage 2). Read DUET/QUEUE_RULES.md first.
MODEL: Sonnet. STOP: USD 30. START: now (origin/main). BRANCH: duet/job41-longhook from origin/main.
FILES: whatifs/room.py, tests/test_job41_long_hook.py, whatifs/core.py (one cell only, see below).
WHY: a Shorts viewer who taps through to the long video must get the answer the Short promised at once, or leaves; YouTube's
advice for the Related-video link is a long video that pays off the Short. Long videos run 8:10-9:00 (core.py RUNTIME_MIN_SEC /
RUNTIME_MAX_SEC ~491) and their topic is the best-measured Short (ladder.py ~290-305, INFERRED).
NOW (INFERRED; re-find by name): the long narration opens with the Short's spoken hook word for word (room.py ~120-126, applied
~472), but nothing makes it ANSWER that hook within the first 5-10 seconds.
DONE: when a long video is built from a Short, the writer's brief in room.py tells it to answer the Short's question (the
outcome) within the first HOOK_ANSWER_S seconds of speech, then go deeper; a cheap code check counts the words before the answer
line (at about 2.5 words a second) and, if late, asks one rewrite of the opening only (max 1). New cell HOOK_ANSWER_S ("10") on
the line right after FACT_CHECK_ON in core.py (~602 on main; NOT near ~491, which stage 1 and 1b change). Long videos NOT built from a Short are unchanged.
Tests: a fake opening answering at word 20 passes; at word 60 asks one rewrite; a long video not from a Short is untouched.
PR TITLE: "Stage 2: the long video answers its Short's hook in 10 seconds (Duet job 41)".
