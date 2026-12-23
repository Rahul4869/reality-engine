# ONEPOST - a film is posted at most once on Instagram and Facebook (23 Dec 2026)
Branch desk/onepost-23dec from main a0cdf021. Nothing real was sent: Meta is a stand-in in tests/test_onepost.py.

## Red on main (25 of the first 30 tests), green now (32 of 32; 2 added later)
- Lost answers (timeout, 500, empty) after Instagram TOOK the Reel: 4 Reels of one film in one pass. Now 1.
- Not taken, or the question gets no answer: main sent again unasked. Now it waits and is asked at the next tick.
- Killed at the publishing call, or the Sheet failed right after it: 2 Reels on Instagram, 2 on Facebook. Now 1.
- A tick during a send of hours took it over after 1 hour. Now 6 hours.
- Green on main and still green: link road, promise frame, Facebook's tries, a clear no.

## Live callers
- publish.reel_out (publish.py:901) asks the platform; called by _ig_finish :937, fb_reel :1080, release._ask_reel release.py:354.
- release._mark (:343) puts id, time and try on record BEFORE the publishing call; passed at :618, :625, :656, run at publish.py:934, :1077. If the Sheet does not take it, nothing is published.
- release._ask_reel (:348), called by _one :694: out = kept; no = sent again inside RELEASE_TRIES_MAX; no answer = RETRY "waiting", no try counted (:703).
- publish.Unsure ends every road: publish.py:1002, release.py:619.
- SENDING_H 6 (:20): never under the longest job (350 min; a test reads the workflows). Price: a Short whose run died waits up to 6 h, was 1 h.
- release.unanswered (:364), called by digests.head :140: one line in the weekly message after a day without an answer.
- No new cell, tab, library or card: the id stands in the record's own `sent`.

## Meta's pages, read 23 Dec
- Container status_code: PUBLISHED, FINISHED, IN_PROGRESS, ERROR, EXPIRED (unpublished after 24 h): developers.facebook.com/docs/instagram-platform/instagram-graph-api/reference/ig-container
- No media id from media_publish: read the container's status_code: .../docs/instagram-platform/content-publishing
- Media list, `since`, newest 10,000: .../instagram-graph-api/reference/ig-user/media
- Facebook video status, publishing_phase.publish_status: .../docs/video-api/guides/reels-publishing

## NOT KNOWN (the pages do not say) and what the code does
- Is a Trial Reel (our default) in the media list? PUBLISHED alone is enough; after an hour it is kept as "container <id>", with no read-back.
- How long after a lost answer can a Reel still come out? FINISHED / "not started" is a no only after 60 minutes (NOT_OUT_MIN, our choice).
- May one container or finish call be sent twice? Never done.

## Joins (git merge-tree)
g2join and onlywords: 0 conflicts (my 32 tests also pass on the tree joined with g2join). troubles 7 and g3online 8: the same lists they have with main itself, none in publish.py, release.py or digests.py.

## Older tests (2 workers)
338 of 339 pass (my 32 included): publish, release, one sender, door, ladder, source pins. Red: test_only_the_judge_writes_a_pass, on this Windows PC only: it opens main's own non-ASCII files in the Windows code page; green with UTF-8. test_fm1_one_sender: its 59/61 minutes became 359/361. ruff: nothing new.

## Not checked
- Nothing against the real Instagram or Facebook; the whole suite was not run.
- If the Sheet fails right after the LAST allowed try went out, the record says FAILED though the Reel is out; his "Keep pushing" then asks first (tested): no second post.
- The carousel (carousel.py:98) asks too; unanswered = recorded FAILED and not retried, as before.
