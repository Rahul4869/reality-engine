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
