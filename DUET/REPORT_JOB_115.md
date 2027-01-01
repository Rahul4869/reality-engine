# Job 115: hostile reading of update 3 (desk/update3-1jan at 074cb1a, read from 13:00 UTC; all red tests still red on its 726c917 of 13:53 UTC), worst first
Red tests: tests/test_job115_*.py, run with WI_FAKE=1, no key, no network; each is RED on 074cb1a and GREEN with the mend below (proved on a copy, then undone). Nothing in whatifs/ is changed. Each fault is new in this update (not in origin/main).

F1 (Q2/Q4) whatifs/comicfilm.py:92 _unmoved(): a film laid aside because our program left its scenes still pictures (own_torn, ownfilm.TORN) says None. So two, or ten, such films in a row never put on the brake (_brake_row: one new film a week). While the program is broken, a new film is written, voiced and painted at the week's pace (6) and laid aside.
  Red: test_job115_tornbrake.py. Switch off: COMIC_WEEK_FIRST = 1.
  Mend: - return True if _brake_stands(d) or d.get("unmoved") == WO.sign() else None  + ... or (d.get("own_torn") and OF.TORN in how) else None   (from whatifs import ownfilm as OF)
F2 (Q1/Q5) whatifs/ownfilm.py:198 order() returns without "lacks" when none of the film's views could be made a picture; step() reads known["lacks"] at :263 and the film's job dies on a KeyError. It does not wait and get drawn again.
  Red: test_job115_ownlacks.py. Switch off: OWN_MOVE_ON = FALSE (back to the bought machine).
  Mend: - if not jobs: return out  + if not jobs: out["lacks"] = len(rows); return out
F3 (Q3) whatifs/release.py:1128-1140 fb_film(): Facebook may not answer a page video's finish (publish.Unsure: "asked again, not sent again"). fb_film counts that as a failed try, and 2 hours later sends the whole film again if the page's list does not show it yet. Then the film is on the page twice.
  Red: test_job115_fbtwice.py. Switch off: FB_FILM_ON = FALSE.
  Mend: + except PUB.Unsure: _save(..., checked=iso(now), note="asked again, never sent again"); return waiting; and at the next pass, for such a note: + PUB.reel_out("facebook", box) first (Unsure = wait, an id = DONE), never fb_video.
F4 (Q3/Q5) whatifs/comicfilm.py:4103 seen_public(): there is one yt_look for ALL private rows, and yt_look takes only the first 50 ids. A film behind 50 private ones that is public is never counted POSTED (no Shorts, no first comment, no day two). A dated first film never leaves FIRST_DATED. While no painted film is POSTED, every next film goes up private first and waits its 48 hours.
  Red: test_job115_seenpublic.py. Switch off: none for the look; PAINT_FIRST_WAIT_H = 0 keeps first films out of FIRST_DATED.
  Mend: - seen = PUB.yt_look(ids)  + seen = {}; for a in range(0, len(ids), 50): seen.update(PUB.yt_look(ids[a:a + 50]) or {})
F5 (Q5) whatifs/ownfilm.py:160 with comicfilm.py:4790: laying a torn film aside closes its urgent card. It is drawn again once a day and torn again, and _whole rings a NEW urgent alarm about the same film every day, for as long as the program is broken.
  Red: test_job115_tornalarm.py. Switch off: OWN_MOVE_ON = FALSE.
  Mend: - _card(p, "torn", ...)  + if now_utc() - parse_iso(p["own_torn_since"]) < timedelta(hours=TORN_MOST_H): _card(p, "torn", ...)
F6 (Q5) whatifs/postlist.py:308 tick(): a look that breaks writes no row but still takes one of the TICK_MOST places. It is asked again every tick, and three such posts keep every other post from its look for 7 days. The page's line counts only what was read.
  Red: test_job115_poststarve.py. Switch off: POST_LIST_ON = FALSE.
  Mend: in the except: + _write(key, h, {k: [WAITING, "the look broke: the next look asks again"] for k in parts_of(kind)}, {}, {}, iso(t), now)
F7 (Q5) whatifs/whowatches.py:101 read(): the channel's question stands first inside the one try of the whole step. If YouTube refuses it every tick, no long film's day 3, day 7 or wishes is ever read; there is one log line a day and nothing on the page.
  Red: test_job115_whowatches.py. Switch off: WHO_WATCHES_ON = FALSE.
  Mend: + try: <the channel's read> except Exception as e: _error(e, now)   (the films' loop goes on)
F8 (Q4) whatifs/scenecut.py:163 carried(): on our own movement's road with FREE_SHORTS_FILM > 0, a further Short takes what is over while the month still wants one more long film. The road below it refuses this, and so do the words of carried itself. Dormant: the cell ships 0.
  Red: test_job115_shortfirst.py. Switch off: FREE_SHORTS_FILM = 0 (as shipped).
  Mend: + n, *_x, over = _after_firsts(now); if 0 < n < min(G.long_kept(now, pace=False), G._pace_left(now, days_left)): return False

NOT PROVEN (left out as findings):
- ownmove.yml has concurrency group "ownmove". A Short's dispatch that queues behind a running film may replace the film's pending run (GitHub's rule), and the film then waits its 40 minutes and draws in its own job. Not testable offline.
- Whether Facebook's page list (type=uploaded) shows an unfinished video: if it does, F3's title match records it DONE unpublished. This needs Meta's live API.
Green with the mends, related tests: test_fbroad/fbcaptions/fbwait_1jan (47), the postlist tests (16), test_ownfilm_2jan (39), 144 tests naming _brake_row/_unmoved/own_torn, test_whowatches_1jan (6). test_v12_owner.py was not run: it hit a 900 s cap.
Verdict: NO. It may not go live as it is. First mend: F1, comicfilm._unmoved counts a torn film, so that a broken drawing program costs one film a week, not six.
