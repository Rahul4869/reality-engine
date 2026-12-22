DUET REPORT CURVE - THE COUNTRIES AND THE RETENTION CURVE OF EVERY SHORT ARE KEPT (22 Dec 2026)

BRANCH desk/curve-22dec from origin/main 844a592. Rs 0: free YouTube Analytics reads. No paid call, no workflow, no pull request, no key read.

WHAT WORKS NOW THAT DID NOT
- lifetime._audience (whatifs/lifetime.py:71) asks once at day 4 and once at day 10 of a Short's life: its views, engaged views and share watched by
  country (dimensions=country), and its retention curve (dimensions=elapsedVideoTimeRatio, audienceWatchRatio). One request each, over its life so far.
- Two new cells at the END of tab Lifetime: country, curve = {"4": [true age in days, rows], "10": [...]}. lifetime.life(ref) gives them back.
- LIVE CALLERS (CHECKED): lifetime.tick calls it at lifetime.py:149; manage.tick calls lifetime.tick at manage.py:465 (paused) and manage.py:617 (running).
- SWITCH: LIFE_ON, default TRUE, as before. No new cell.
- NOBODY ACTS ON THE TWO CELLS YET: the dashboard (dash.py:1174) reads only the verdict. They are kept and readable; using them is a next build.

WHAT YOUTUBE'S REFERENCE SAYS. The pages on developers.google.com could not be opened here (the machine's network refuses the host), so this is read from
a web search's extracts of those pages: CHECKED only that far.
- Curve: exactly one video as filter, audienceType optional, 100 points from 0.01 to 1.0. Country: a video filter is allowed, with views, engagedViews and
  averageViewPercentage. Too small a sample: the rows are left out, the thresholds are not published; that a curve can be missing too is INFERRED.
- So an empty cell means "YouTube shows nothing", and a Short's countries can add up to less than its views.

DECIDED (smaller change)
- "Never asked twice for one day mark" is kept to the letter: a request refused at day 4 is not repeated; the day-10 request covers the whole life again.
- A Short first met after day 10 is asked once, with its true age. A Short whose row was read after day 10 BEFORE this merges is not gone back for.
- A refused request leaves one WARN line, so a request YouTube never accepts does not look like a small Short.
- YouTube is 48 to 72 hours late: day 4 shows about the first two days, day 10 about the first week.

TESTS (tests/test_desk_curve.py, WI_FAKE=1). RED first: 14 failed, 1 passed (a guard: a long video is not asked); then "another shape" and "a refusal is said
in the log" were each added red. GREEN: 17 passed. Three deliberate breaks of the code (long videos, the once-only rule, the empty answer) turn them red.
NEARBY (MEASURED on this branch and desk/tracker-22dec joined): 28 test files, 632 tests, 631 passed; the one red (test_integration, "claude-0") read my scratch folder's
name as a model name and passes in the repository's own folder. Offline rehearsal of this branch alone, and of both joined: GREEN. python tools/plan_guard.py GREEN, gen_docs leaves no diff.
The three version() values are the same before and after: filmjudge 6c6385c10ac3, topicgate fd6dc0647683, stillsproof 6531934f93dd.

NOT CHECKED: a real answer of YouTube (no key here); the first Short past day 4 after the merge shows it. The whole suite (GitHub, with a pull request).
IN THE PAPERS: nothing wrong found. Beside it: hours.by_country already reads watch MINUTES by country, but only for translated and held-out Shorts.
FILES OTHERS ALSO TOUCH: whatifs/lifetime.py and whatifs/core.py (origin/duet/job56-firstfive): its lines are untouched, a trial merge has no conflict and both
builders' tests pass together (58). docs/CURRENT/SYSTEM.md is generated: after any merge run tools/gen_docs.py.
