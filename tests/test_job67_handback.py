"""Job 67 part 5 (25 Dec 2026): THE PIPELINE FINDS OUT BY ITSELF WHEN IT MAY UPLOAD AGAIN (whatifs/handback.py, its state in the one cell POST_BY_HAND_STATE). On planted figures of tab Lifetime - YouTube's views by
source, SHORTS = the Shorts feed, by Pacific day: nine films no trial; ten, one trial; a third exactly = yes; a little less = no and 30 days; YouTube silent for a week = nothing decided; a late upload by the pipeline counts as
the trial; the way back once. Offline, no money."""
import datetime as dt, glob, json, re
from whatifs import core, publicdoor as DOOR
from whatifs.core import iso

T0 = dt.datetime(2027, 1, 1, 18, 0, tzinfo=dt.timezone.utc)
H = lambda h: dt.timedelta(hours=h)
D = lambda d: dt.timedelta(days=d)

def _on(setting):
    for k, v in (("POST_BY_HAND_ON", "TRUE"), ("PAUSED", "FALSE"), ("JUDGE_FROM", ""), ("TWO_SCREENS_ON", "FALSE")): setting(k, v)

def life(i, at, two=(150, 150), later=40, covered=4, sources=True, program=False, own=False):
    """One Short on tab Lifetime: public at `at`, `two` = its views from the Shorts feed on its Pacific days 0 and 1, `later` on day 2."""
    y, k = f"YT{i:09d}", f"SH{i}"
    src = json.dumps({"SHORTS": [[0, two[0], two[0] // 2], [1, two[1], two[1] // 2], [2, later, later // 2]], "YT_SEARCH": [[0, 9, 4]]}) if sources else ""
    core.store().append("Lifetime", [{"yt_id": y, "video_key": k, "kind": "short", "published": iso(at), "sources": src, "covered": covered}])
    if program or own: core.store().append("Upload_Hashes", [{"ts": iso(at), "yt_id": y, "kind": "short", "file_sha": "x", "script_sha": "y", "public_at": ""}])
    if own: DOOR.record_hand(k, y, own=True)
    return k

def hands(n, start=T0, two=(150, 150), later=40):
    return [life(i, start + D(i), two=two, later=later) for i in range(n)]

def film(fid, made, **kw): return {"id": fid, "kind": "short", "made": iso(made), **kw}

def lines(word=""): return [r for r in core.store().rows("Owner_Actions") if str(r.get("dedupe_key") or "").startswith(f"plan_turn|handback|{word}")]

def plain(text): assert text.isascii() and "shown" not in text.lower() and not re.search(r"\b[A-Z]+_[A-Z_]+\b|\w+\.py|None|TRUE|FALSE", text), text

def test_nine_films_no_trial_ten_one_trial_never_two_and_never_a_hits_next_film(setting):
    from whatifs import handback as HB
    _on(setting); hands(9); now = T0 + D(20)
    assert HB.daily(now) == "" and HB.step("short") == 1 and HB.by_hand(film("NEW1", now), take=True) is True
    life(9, T0 + D(9)); assert HB.daily(now) == "draft" and HB.step("short") == 2
    assert HB.by_hand(film("HIT", now, follow_of="SH3"), take=True) is True                       # a hit's next film is never the draft
    assert HB.by_hand(film("NEW2", now), take=True) is False and HB.state()["film"] == "NEW2"       # the next one whose turn it is: one at a time
    assert HB.by_hand(film("NEW3", now), take=True) is True and HB.by_hand() is True                # never two at a time; the others by hand
    assert HB.by_hand(film("NEW2", now)) is False                                                  # every reader of it asks the same
    assert HB.daily(now + H(1)) == "wait" and len(lines("draft")) == 1

def test_a_third_exactly_is_yes_and_from_then_on_every_film_goes_up_by_the_program(setting):
    from whatifs import handback as HB
    _on(setting); hands(10, two=(130, 130), later=40); now = T0 + D(15)                            # 300 in 3 days
    assert HB.daily(now) == "draft"
    for j in range(3):
        fid = f"SH{50 + j}"; assert HB.by_hand(film(fid, now + D(j * 4)), take=True) is False
        life(50 + j, now + D(j * 4 + 1), two=(40, 30), later=30, program=True)                     # 100 in 3 days: a third exactly
        want = "yes" if j == 2 else "draft"
        assert HB.daily(now + D(j * 4 + 5)) == want
    st = HB.state(); assert st["mode"] == "program" and st["base"] == 300
    assert HB.by_hand() is False and HB.by_hand(film("NEXT", now + D(20))) is False and HB.by_hand(film("OLD", T0 + D(14))) is True
    c, = lines("yes"); plain(c["text"]); assert "100 views" in c["text"] and "300" in c["text"] and "nothing" in c["text"].lower()
    setting("POST_BY_HAND_ON", "FALSE"); assert HB.by_hand(film("OLD", T0 + D(14))) is False and HB.by_hand() is False and HB.daily(now + D(20)) == ""

def test_a_little_less_is_no_by_hand_as_before_and_asked_again_after_30_days(setting):
    from whatifs import handback as HB
    _on(setting); hands(10, two=(130, 130), later=40); now = T0 + D(15)                            # 300 in 3 days
    HB.daily(now)
    for j in range(2):                                                                             # two failing drafts in a row -> step 1
        HB.by_hand(film(f"SH{50 + j}", now + D(j * 5)), take=True)
        life(50 + j, now + D(j * 5 + 1), two=(40, 30), later=29, program=True)                     # 99 < 100
        at = now + D(j * 5 + 5); want = "no" if j == 1 else "draft"
        assert HB.daily(at) == want
    st = HB.state(); assert st["mode"] == "hand" and st["next"] == iso(at + D(30)) and HB.by_hand(film("NEXT", at), take=True) is True and HB.by_hand() is True
    c, = lines("no"); plain(c["text"]); assert "300" in c["text"] and "30 days" in c["text"]
    assert HB.daily(at + D(29)) == "" and HB.daily(at + D(30)) == "draft"

def test_youtube_silent_for_a_week_decides_nothing_and_fewer_than_five_wait(setting):
    from whatifs import handback as HB
    _on(setting); hands(10); now = T0 + D(15)
    HB.daily(now); HB.by_hand(film("SH50", now), take=True); pub = now + D(1); life(50, pub, two=(0, 0), program=True, sources=False)
    assert [HB.daily(pub + D(3 + d)) for d in range(7)] == ["wait"] * 7 and HB.step("short") == 2 and len(lines("no")) == 0
    core.store().update("Lifetime", "yt_id", "YT000000050", {"sources": json.dumps({"SHORTS": [[0, 500, 200]]}), "covered": 2})
    assert HB.daily(pub + D(11)) == "wait" and len(lines("no")) == 0                               # less than 3 whole days

def test_a_late_upload_by_the_pipeline_after_the_ten_is_the_trial_and_none_is_spent(setting):
    from whatifs import handback as HB
    _on(setting); hands(10, two=(130, 130), later=40); now = T0 + D(10)
    assert HB.daily(now) == "draft" and HB.step("short") == 2 and HB.by_hand(film("NEW", now), take=True) is False
    assert HB.state()["film"] == "NEW" and HB.by_hand(film("NEW2", now), take=True) is True

def test_the_way_back_once(setting):
    from whatifs import handback as HB
    _on(setting); HB._keep({"mode": "program", "base": 300, "program_from": iso(T0), "trials": []}); yes = T0
    for j in range(2): life(60 + j, yes + D(1 + j), two=(30, 30), later=20, program=True)          # 80 < 100
    life(70, yes + D(2), two=(500, 500), later=200)                                                # a person's film does not count
    assert HB.daily(yes + D(8)) == ""                                                              # two program films: not yet
    life(64, yes + D(5), two=(30, 30), later=20, program=True); back = yes + D(9)
    assert HB.daily(back) == "back"; st = HB.state(); assert st["mode"] == "hand" and st["back_at"] == iso(back) and st["next"] == iso(back + D(30))
    c, = lines("back"); plain(c["text"]); assert "80 views" in c["text"] and "300" in c["text"]
    assert HB.by_hand(film("AFTER", back + H(1)), take=True) is True and HB.by_hand() is True and HB.by_hand(film("BETWEEN", yes + D(2))) is False
    assert HB.daily(back + D(29)) == ""                                                            # waits 30 days before trying again

def test_the_program_keeps_uploading_when_its_five_hold_a_third(setting):
    from whatifs import handback as HB
    _on(setting); HB._keep({"mode": "program", "base": 300, "program_from": iso(T0), "trials": []}); yes = T0
    for j in range(3): life(60 + j, yes + D(1 + j), two=(40, 40), later=20, program=True)          # 100 >= 100
    assert HB.daily(yes + D(9)) == "kept" and HB.daily(yes + D(10)) == "kept" and HB.by_hand() is False and not lines()

def test_a_trial_film_that_will_never_go_public_gives_its_turn_to_the_next(setting):
    from whatifs import handback as HB
    _on(setting); hands(10); now = T0 + D(15); HB.daily(now); HB.by_hand(film("SH50", now), take=True)
    core.store().append("Specials", [{"id": "SH50", "kind": "short", "status": "FILE_HELD (a check)"}])
    assert HB.daily(now + D(1)) == "draft" and HB.state()["film"] == "" and HB.by_hand(film("SH51", now + D(1)), take=True) is False

def test_every_reader_asks_the_one_function_and_the_cell_keeps_its_default():
    assert core.DEFAULTS["POST_BY_HAND_ON"][0] == "TRUE" and core.DEFAULTS["POST_BY_HAND_STATE"][0] == "{}"
    readers = [p for p in glob.glob("whatifs/**/*.py", recursive=True) if 'S("POST_BY_HAND_ON"' in open(p, encoding="utf-8").read()]
    assert readers == ["whatifs/handback.py"], readers
    want = {"whatifs/scenecut.py": 1, "whatifs/release.py": 4, "whatifs/shorts2.py": 1, "whatifs/shown.py": 1, "whatifs/storyrun.py": 1}
    assert {p: open(p, encoding="utf-8").read().count("HB.by_hand(") for p in want} == want
    assert "HB.daily()" in open("whatifs/manage.py", encoding="utf-8").read()

def test_hand_full_holds_nothing_once_the_program_uploads(setting, monkeypatch):
    from whatifs import handback as HB, shorts2 as SH
    _on(setting); monkeypatch.setattr(SH, "on_way", lambda rows, now=None: [{"status": SH.HAND_WAITS}] * 5)
    assert SH.hand_full() == DOOR.BY_HAND_WHY
    HB._keep({"mode": "program", "program_from": iso(T0)}); assert SH.hand_full() == ""

def test_five_shorts_of_the_program_the_feed_shows_to_nobody_stop_the_story_shorts_until_one_is_seen(setting, monkeypatch):
    """1 Jan 2027: with the hand road off nobody read whether YouTube shows the program's Shorts: money could go for months into story Shorts nobody sees. The scene Shorts go on: they serve Instagram and Facebook too."""
    from whatifs import handback as HB, shorts2 as SH, silence as SIL, storyshort as STY, unwatched as UNW
    _on(setting); setting("POST_BY_HAND_ON", "FALSE"); setting("STORY_ON", "TRUE"); monkeypatch.setattr(DOOR, "judge_ready", lambda *a, **k: (True, "")); monkeypatch.setattr(DOOR, "felt_lock", lambda: ""); monkeypatch.setattr(UNW, "claude_waits", lambda now=None: ""); monkeypatch.setattr(DOOR, "google_short", lambda *a: ""); monkeypatch.setattr(DOOR, "youtube_refuses", lambda: "")
    may = lambda **k: DOOR.may_start("short", T0 + D(30), form="D", **k); assert STY.on() and may()[0]
    for i in range(4): life(i, T0 + D(i), two=(30, 20), program=True)
    life(20, T0 + D(9), two=(0, 0)); life(21, T0 + D(9), two=(0, 0), program=True, sources=False); assert HB.daily(T0 + D(10)) == "" and not HB.feed_shut() and may()[0] and not lines()      # four, one a person put up, one YouTube says nothing of: no answer
    life(4, T0 + D(5), two=(60, 39), program=True); assert HB.daily(T0 + D(11)) == "" and HB.feed_shut(); ok, why = may(); assert not ok and DOOR.skipped(why) == "feed" and not may(follow=True)[0] and may(scene=True)[0]
    HB.daily(T0 + D(12)); c, = lines("feed"); plain(c["text"]); assert "Shorts feed" in c["text"] and "long films" in c["text"] and any("Shorts feed" in w for w, _d in SIL._doors(T0 + D(12), T0))
    life(5, T0 + D(12), two=(60, 40), program=True); HB.daily(T0 + D(15)); assert not HB.feed_shut() and may()[0] and len(lines("feed")) == 2      # the sixth is seen: it goes on by itself

def test_the_reading_of_the_program_shorts_keeps_the_state_of_the_hand_road(setting):
    from whatifs import handback as HB
    _on(setting); HB._keep({"mode": "program", "base": 300, "program_from": iso(T0), "trials": []})
    for i in range(5): life(i, T0 + D(i), two=(100, 100), later=50, program=True)
    HB.daily(T0 + D(9)); assert HB.state()["mode"] == "program" and not HB.feed_shut()
    setting("POST_BY_HAND_ON", "FALSE"); HB._keep({"mode": "program", "base": 300, "program_from": iso(T0)})
    for i in range(5): core.store().update("Lifetime", "yt_id", f"YT{i:09d}", {"sources": json.dumps({"SHORTS": [[0, 0, 0], [1, 0, 0]]})})
    HB.daily(T0 + D(10)); assert HB.state()["mode"] == "program" and HB.feed_shut(); setting("PAUSED", "TRUE"); life(6, T0 + D(9), two=(900, 0), program=True); HB.daily(T0 + D(13)); assert HB.feed_shut()
    setting("PAUSED", "FALSE"); setting("POST_BY_HAND_ON", "TRUE"); HB._keep({"mode": "hand", "feed": "closed"}); assert not HB.feed_shut()
