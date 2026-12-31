# K65: the whole long film also on the Facebook page (branch kiro/k65-facebook-film, from origin/main)

Rules: public repo (no key, name, address, Sheet id, no story text), LF and ASCII, nothing in proving/ or shim/, no merge, no workflow started, nothing paid. Read whatifs/publish.py (fb_reel, its read-back, _meta_refusal, _fault, the release table), whatifs/meta_keys.py, whatifs/release.py and the tests that cover fb_reel before you write.

WHY. A long film (16:9, 8 to 15 minutes) stands on YouTube only. fb_reel sends only 3 to 90 seconds. The page can show the whole film.

WHAT.
1. publish.fb_film(path, title, description, thumb, ref, before): sends the finished 16:9 file to the page as an ordinary page video by Meta's resumable upload for pages. Look the present address and fields up in Meta's own Graph API documentation (Video API, resumable upload, page videos) and name the page in a comment. Same care as fb_reel: read back what stands there, never send a film twice (before = the post found again after a stop), refusal reasons in plain words, FAKE and fault roads for the offline tests, the version cell the other Meta calls use.
2. When: 24 hours after the film is public on YouTube; at once when the first 48 hour reading says YouTube showed it to nobody (under 100 showings) and it is not there yet. Never while the pipeline is paused, never a film that is private, held, refused by the public door, or joined out of others.
3. Text: the film's own description without the YouTube chapters block, first line the title's question, last line "More films on YouTube: " plus the channel name from its cell. The film's own thumbnail as cover.
4. Two cells in core.py: FB_FILM_ON default FALSE (one plain sentence), FB_FILM_AFTER_H default 24.
5. Its views and its watch time (what the API gives for page videos) are read with the other Meta numbers and stand on the release row; not readable = "not known", never 0. They do not go into YouTube's learning numbers.
6. A failure on Facebook never holds or changes anything on YouTube or Instagram.

TESTS red before, green after: sent once; not sent twice after a stop in the middle; not sent private/held/paused; sent early when nobody was shown it; a refusal is told once and does not loop; switch off = byte for byte today's behaviour. docs/CURRENT/SYSTEM.md by python -m tools.gen_docs. Whole suite with WI_FAKE=1.

DONE = the branch pushed with DUET/REPORT_K65.md (at most 40 lines: what changed file:line, red and green, what only a real page can prove). If you may not push, leave the whole change as one patch in your answer. LAST HOUR 23:15 UTC.

## THE FULLER ORDER (added 1 Jan 00:35 IST: where it differs from the text above, THIS rules)

FILES. whatifs/publish.py, whatifs/release.py, whatifs/seo.py, whatifs/publicdoor.py, whatifs/core.py (2 cells), the tick in whatifs/manage.py, docs/CURRENT/PLATFORM_FACTS.md, tests/test_fbroad_1jan.py

ORDER. Branch from origin/main. (a) publish.fb_video(path, title, description, cover, ref, before): POST /{page}/videos in pieces (upload_phase start, transfer, finish; read Meta's page 'Graph API Page Videos' first for host and chunk rules). Same habits as fb_reel: record before the finish call, read back, MK.check_reply, AI label where Meta takes it, FAKE stand-in. (b) release._facebook: an upright file of 3 to 90 s goes by fb_reel as today, a longer one by fb_video; release.fit and META_FILE stop refusing it. (c) Whole films: release.fb_film(now), called in the tick, takes ONE public long film without a Facebook record, 22 hours after it went public (cell FB_FILM_AFTER_H 22; switch FB_FILM_ON, shipped TRUE). First ask the page's own video list: the same title there = record it as put up by hand, never send twice. File no longer kept = record that, never render again. A new road in publicdoor.ROADS ('the whole film on the Facebook page'); the door is asked before every send. Three tries, then one plain line in the log. (d) seo.texts: no YouTube link in any Facebook text. If the whole film stands on our page: 'Full film: <facebook permalink>'; else 'The full film is on YouTube: <title>'. Links to Facebook are not counted by Meta (help page 1929252614431792: 8 outside links a month). No model call, no money. Nothing goes out in a pause.

TESTS. New, red first: 120 s takes the new road, 60 s the old one; a failed finish is found again and not sent twice; a film with the same title already on the page is recorded, not sent; not before hour 22; closed door = nothing sent; paused = nothing sent; no 'youtu.be' in any Facebook text; the page link stands there when the film is on the page. Then test_v12_release, test_partb_d_release, test_m9_public_door, test_fm1_one_sender, test_seo_words, test_twice_roads_24dec, plan guard, free rehearsal.

FB_FILM_ON ships TRUE, FB_FILM_AFTER_H 22. The early road (48 hour reading says nobody was shown the film) stays from the text above.
