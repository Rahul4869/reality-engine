# Report job 110: one strict list for every post (branch duet/job110-postlist, from desk/all-1jan d7f2bd83)

WHAT THE LONELY CHANNEL GAINS: every post is read back by itself at 2, 24 and 72 hours after it is public; what YouTube lacks and the code can make is sent once and read back, the rest is named, with one line for the dashboard ("whole", or what is missing and since when). Before, only the hand-put films of data/hand_films.json were finished.

WHERE (file:line)
- whatifs/postlist.py (new): LISTS (data, one tuple a kind: yt_long, yt_short, ig_reel, fb_reel, fb_long); before() the Short waiting for its hour; look() one look; due() which look; youtube() takes wholefilm.finish whole (description, tags, captions, playlist sent once and read back; title, cover, category, audience named); meta() Instagram and Facebook read and named; numbers(); board(); tick().
- whatifs/manage.py:742-744: the tick calls postlist.tick() right after wholefilm.hand(), never while paused.
- whatifs/core.py DEFAULTS POST_LIST_ON TRUE; tests/data/standards.json; whatifs/data/decided_no_trace.json (its trace is its own Feature_Ledger rows); docs/CURRENT/SYSTEM.md (gen_docs); docs/CURRENT/ENFORCEMENT_MATRIX.md (one row).

RED AND GREEN: tests/test_postlist_1jan.py, 14 tests, red on the start commit (postlist missing), green now:
- a Short public without its captions gets them once, the row says FIXED, the second run sends nothing, the 24 hour look reads them as there
- a part that stays empty is sent three times in all (2, 24, 72), then named
- a reel whose platform does not answer waits (status "waiting"), it is not called missing
- the 24 hour look after a pause of two days happens once; a late run makes only the newest look due
- a public post's title, cover and audience are read and named, never changed (yt_set_title and yt_dress fail the test if called)
- an own story Short is not blamed for the missing link; a scene Short whose film is named nowhere says so
- a film a person posted whole is read and never written to; PAUSED: nothing is sent, nothing is read; switched off: nothing
- before its hour: read once, its caption file made, the post's status unchanged (no new hold); numbers copied, no model asked
Older tests (352 files naming manage.py or core.py): the first half ran, 3,400 tests, 3 red and the same 3 red on the start commit d7f2bd83 (test_job3_short_formats format b, test_long_road mixed line, test_clickkept covers); every test file that runs manage.tick(), where the list is called, then ran in full: 977 more, all green (06:50 to 07:42 UTC). NOT RUN: the rest of the files that only name core.py or manage.py, about 2,900 tests (the local machine takes over 3 hours for them). plan_guard GREEN.

WHAT EACH PLATFORM CAN DO THROUGH publish.py (read in the code, not guessed)
- YouTube reads: yt_read (title, description, tags, category, language, privacy, kids, AI answer, processed, HD, own cover, publish hour), yt_has (our own caption file, the playlist). Sets: yt_finish (only empty description, tags, languages), yt_captions, yt_playlist, yt_set_label (AI answer). The first comment is ladder.own_comment's (its own record is read).
- Instagram reads: ig_read (caption, AI answer, cover, address). Facebook reads: fb_read (description, published, length, address). Neither has a call that changes a post once it is out: their parts are read and named.
- Not on the list as faults (cannot be set from outside): YouTube end screens, a Short's related video, pinning a comment; Facebook's cover and AI answer cannot even be read back.

NUMBERS (kept on the row, nothing decided on them): shown and clicked from tab Reach (daily, YouTube Analytics is 48 to 72 hours late), stayed from tab Lifetime (at3). So the 2 and 24 hour looks have no numbers in practice; the 72 hour look may have the first day. Instagram and Facebook: nothing is kept by the code today, so nothing is copied.

COST: Rs 0. YouTube quota a look: about 55 units read only (videos.list 1 twice, captions.list 50, playlist reads 2); a send adds 51 (description), 400 (caption file), 50 (playlist) or 50 (AI answer). At about 3 YouTube posts a day, 3 looks each: about 500 units a day, at worst about 5,500 on a day where everything is missing, of the free 10,000.

CELLS TO SET: none (POST_LIST_ON TRUE is the standard).

NOT PROVEN WITHOUT REAL POSTS
- The public hour of a reel on Instagram or Facebook is taken as its Short's (shown.public_hours); a reel put up later is looked at early and waits.
- The before-list covers Shorts handed to Publishing; a long film's hour is set by comicfilm and is not read before it (its looks after it are).
- The teaser row (job 109) is read only once SCENE_TEASER_ON exists in core; on this branch it does not, so the part stands as N/A.
