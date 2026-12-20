DUET JOB 40 - G6: EVERY SHORT LINKED TO ITS LONG VIDEO (stage 2). Read DUET/QUEUE_RULES.md first (same branch).
MODEL: Sonnet. STOP: USD 30. START: now (origin/main). BRANCH: duet/job40-linkpack from origin/main.
FILES: whatifs/shortslab.py, tests/test_job40_linkpack.py, whatifs/core.py (one cell only, see below).
WHY: YouTube lets a Short carry a "Related video" link to a long video; it can be set only in YouTube Studio, not by the API
(YouTube Help answer 14075157). It moves Shorts viewers to long videos (watch hours: the 8,000-hour road from 1 Feb 2027).
NOW (read on desk/stage1b-19dec by a helper, INFERRED for you; re-find by name on main): shortslab.link_pack (shortslab.py:33-47),
called on Sundays (manage.py ~1109), sends Studio edit links only for Shorts above the week's median views, at most 4 a week, and
its card never names WHICH long video to link (standalone Shorts carry only their own id, shortslab.py:15-17).
DONE: link_pack lists EVERY public Short of the week, each with (a) its Studio edit link, (b) the URL of its matching long video:
the long video built from it (the Ladder row's episode_id), else growth.related_episode, else the newest long video, said as
"newest" - and the card stays one compact list he taps through (item 629: a few taps allowed). A new cell
LINK_PACK_ALL ("TRUE": every Short; "FALSE": the old above-median rule) goes on the line right after SHORTS_LINK_MAX in core.py
(~894 on main; chosen away from every line stage 1 and 1b change). Do not touch manage.py. Tests: 6 Shorts, 2 with a ladder episode,
1 with related_episode, 3 with neither -> 6 rows, each with the right long URL; LINK_PACK_ALL FALSE -> the old behaviour.
PR TITLE: "Stage 2: every Short linked to its long video (Duet job 40)".
