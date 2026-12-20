DUET JOB 42 - G12b: R&D'S STANDING MONTHLY TOPICS (stage 2). Read DUET/QUEUE_RULES.md first.
MODEL: Sonnet. STOP: USD 20. START: now (origin/main). BRANCH: duet/job42-rndtopics from origin/main.
FILES: whatifs/org/rnd.py, tests/test_job42_rnd_topics.py, whatifs/core.py (one cell only, see below).
WHY: on 20 Dec, gaps were found that sat in YouTube's own unchanged rule pages; the pipeline's R&D only asks questions it derives
from gaps each run (rnd.gaps, org/rnd.py ~270-363) plus one open policy question every 28 days (~360-361). No cell adds a topic.
It runs on the pipeline's own Sonnet chain inside D2's Rs 300 a month (org/registry.py ~21), checked before each question.
DONE: a new cell RND_STANDING_TOPICS on the line right after RESEARCH_ON in core.py (~537), holding these four topics separated by
" | ", each asked once a month (one P1 question each, inside the same D2 cap, never past it):
 1. How YouTube tests a new Short and which signals rank it: chose to view vs swiped away, average view duration and % viewed,
    likes, surveys; what changed this month (sources: support.google.com/youtube, blog.youtube).
 2. Where YouTube draws the inauthentic / repetitive content line for AI-made channels (Help 1311392) and what changed.
 3. What the YouTube API cannot do that Studio or the app can (Related video link, Shorts classification) and what changed.
 4. What turns Shorts viewers into subscribers and long-video watch hours, with official or measured sources.
Each answer goes the road R&D's answers already go (an action or a note). Tests: the cell's 4 topics appear once in a month's
agenda; not again in the same month; a spent D2 cap asks none.
PR TITLE: "Stage 2: R&D's standing monthly topics (Duet job 42)".
