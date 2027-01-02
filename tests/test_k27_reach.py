"""JOB K27, five helps for reach (whatifs/reachhelps.py). Each works; each breaks at every step and the post stays as it was; twice is once; a woken
Short always comes back. All offline: the stand-in platforms, a small film made by ffmpeg here."""
import contextlib
import datetime as dt, glob, inspect, json, os, shutil, subprocess
import pytest
from whatifs import core, publish as PUB, release as REL, publicdoor as DOOR, reachhelps as RH

UTC = dt.timezone.utc
H, M, D = dt.timedelta(hours=1), dt.timedelta(minutes=1), dt.timedelta(days=1)
T0 = dt.datetime(2026, 12, 30, 18, 0, tzinfo=UTC)          # the film goes public; the hours after it cross a day, a month and a year
SID = "SHK27A"
LINES = [[0.2, 5.0, 0, "kling", False, "Your moon just changed its mind."], [6.0, 12.0, 1, "kling", False, "You reach out for it."], [13.0, 19.0, 2, "kling", False, "The sea stays where it is."],
         [20.0, 26.5, 3, "kling", False, "Nobody else has noticed yet."], [34.0, 39.0, 4, "kling", False, "It was never yours to keep."]]


def _ff(*a): subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *a], check=True, timeout=300)


@contextlib.contextmanager
def _patched():
    """What is set in here is undone at its end (the proof's serial runner gives `monkeypatch` no `context`: tests/test_v12_floor.py)."""
    m = pytest.MonkeyPatch()
    try: yield m
    finally: m.undo()

@pytest.fixture(scope="module")
def film():
    """Made once a process: a test file asks for no `tmp_path_factory` (tests/test_v12_floor.py)."""
    from tests.conftest import _TMP
    p = os.path.join(_TMP, "k27_master.mp4")
    if not os.path.exists(p):
        _ff("-f", "lavfi", "-i", "testsrc2=size=360x640:rate=30:duration=40", "-f", "lavfi", "-i", "sine=frequency=330:duration=40", "-c:v", "libx264", "-preset", "ultrafast",
            "-pix_fmt", "yuv420p", "-c:a", "aac", "-ar", "48000", "-shortest", p)
    return p


@pytest.fixture(autouse=True)
def _world(setting):
    PUB.FAKE_FAULTS.clear(); setting("UPLOAD_LOCK", "off"); yield; PUB.FAKE_FAULTS.clear()


def short(film, sid=SID, when=T0, platforms=("youtube", "instagram", "facebook"), live=True, **more):
    """A Short that is out on the stand-in platforms, its records as release.py leaves them."""
    vid = f"FAKE_{sid}.mp4"; shutil.copyfile(film, os.path.join(PUB._fake_drive(), f"{sid}.mp4")); digest = REL.sha(film)
    row = {"ts": core.iso(when - H), "id": sid, "kind": "short", "title": "The Second Your Moon Changed", "status": "POSTED", "file": f"drive:{sid}.mp4", "sha": digest, "yt_id": vid,
           "made": core.iso(when - H), "checks": "pass", "sec": 40, "line_map": json.dumps(LINES), "premise": "What if the Moon left tonight?",
           "script": "Your moon just changed its mind.\nYou reach out for it.", **more}
    core.store().append("Specials", [row]); DOOR.record(sid, "pass", digest=digest); DOOR.record_sent(sid, digest, vid)
    tx = RH.held(REL.texts(row)); body = REL.want_youtube(tx)[0]
    if "youtube" in platforms:
        PUB._fake_put("youtube", vid, sent=body, at=core.iso(when))
        REL._save(sid, "youtube", when, native_id=vid, state=REL.DONE, sha=digest, sent=body, receipts={})
    for p, mid, sent in (("instagram", f"FAKE_IG_{sid}", PUB.ig_reel_params(tx["instagram"]["caption"])), ("facebook", f"FAKE_FB_{sid}", PUB.fb_reel_finish(tx["facebook"]["description"], f"FAKE_FB_{sid}"))):
        if p not in platforms: continue
        PUB._fake_put(p, mid, sent=sent); REL._save(sid, p, when, native_id=mid, state=REL.DONE, sha=digest, sent=sent, receipts={"trial": [REL.OFF, ""]} if p == "instagram" else {})
        if live: RH.released(sid, p, REL.DONE, when)
    return row


def posts(prefix): return [json.load(open(f)) for f in sorted(glob.glob(os.path.join(core.WORK, "_platform", prefix + "_*.json")))]
def stories(): return [x for x in posts("igpost") if x["sent"]["media_type"] == "STORIES"], posts("fbstory")
def trials(): return [x for x in posts("igpost") if "trial_params" in x["sent"]]
def led(feature, sid=SID): return [r["status"] for r in RH._read() if r["feature"] == feature and r["episode_id"] == sid and r["status"] != "claim"]
def rec(p, sid=SID): return next(r for r in REL.records(sid) if r["platform"] == p)
def privacy(sid=SID): return PUB.yt_read(f"FAKE_{sid}.mp4")["privacy"]
def job(now): RH.work(now); RH.tick(now)      # the job that has ffmpeg, then the clock
def few(views, sid=SID): PUB.FAKE_FAULTS.setdefault("youtube", {}).setdefault("stats", {})[f"FAKE_{sid}.mp4"] = {"views": views}


def post_of(sid=SID):
    """Everything that says where the post stands (the help's own line in column reach is not part of it)."""
    row = next(r for r in core.store().rows("Specials") if r["id"] == sid)
    return ({k: row.get(k) for k in ("status", "yt_id", "ig", "fb", "title", "file", "sha")},
            {r["platform"]: {k: r.get(k) for k in ("native_id", "state", "sha", "sent", "got", "receipts", "tries", "note", "checked")} for r in REL.records(sid)})


def break_write(monkeypatch, tab, **match):
    """The Sheet refuses the rows that match; returns the undo."""
    st = core.store(); real = st.append
    def append(t, rows):
        if t == tab and any(all(str(r.get(k, "")).startswith(v) for k, v in match.items()) for r in rows): raise RuntimeError("planted: the Sheet did not take the row")
        return real(t, rows)
    monkeypatch.setattr(st, "append", append)
    return lambda: monkeypatch.setattr(st, "append", real)


def boom(*a, **k): raise RuntimeError("planted fault")


# ------------------------------------------------------------------ 2. an odd minute
def test_a_planned_time_leaves_the_quarter_mark_later_and_always_the_same_for_one_film(setting):
    for quarter in (0, 15, 30, 45):
        for i in range(40):
            t = T0.replace(minute=quarter); got = RH.planned(t, f"SH{i}")
            assert 2 <= (got - t).total_seconds() / 60 <= 8 and got.minute % 15 and got == RH.planned(t, f"SH{i}") == RH.planned(got, f"SH{i}")
    assert len({RH.planned(T0, f"SH{i}").minute for i in range(100)}) == 7
    assert RH.planned(T0.replace(minute=7), "SH1") == T0.replace(minute=7)
    setting("ODD_MINUTE_ON", "FALSE"); assert RH.planned(T0, "SH1") == T0


@pytest.mark.parametrize("t", [dt.datetime(2026, 12, 31, 23, 45, tzinfo=UTC), dt.datetime(2027, 1, 1, 0, 0, tzinfo=UTC), dt.datetime(2026, 12, 31, 18, 15, tzinfo=UTC),
                               dt.datetime(2027, 2, 28, 18, 30, tzinfo=UTC), dt.datetime(2027, 3, 14, 6, 45, tzinfo=UTC)])
def test_the_odd_minute_never_carries_a_film_over_a_day_or_a_month_anywhere(t):
    from zoneinfo import ZoneInfo
    for i in range(20):
        got = RH.planned(t, f"EP{i}")
        for zone in ("UTC", "America/New_York", "Asia/Kolkata", "Asia/Kathmandu"):
            z = ZoneInfo(zone); assert got.astimezone(z).date() == t.astimezone(z).date(), zone


@pytest.mark.parametrize("now", [dt.datetime(2026, 12, 16, 6, 0, tzinfo=UTC), dt.datetime(2026, 12, 31, 23, 30, tzinfo=UTC), dt.datetime(2027, 3, 13, 23, 0, tzinfo=UTC)])
def test_a_shorts_hour_is_odd_and_still_keeps_the_hours_between_two_films(now, setting):
    from whatifs import storyrun as RUN
    setting("PUBLIC_GAP_H", "4"); plain = RUN.slot(now); mine = RUN.slot(now, whose=SID)
    assert plain.minute == 0 and mine.minute % 15 and 2 <= (mine - plain).total_seconds() / 60 <= 8
    other = mine + 4 * H - M                                    # a film promised a minute under four hours after that hour: the hour is refused, moved or not
    core.store().append("Owner_Actions", [{"id": "A1", "kind": "special_ready", "status": "OPEN", "episode_id": "SHOTHER", "expires_at": core.iso(other)}])
    next_ = RUN.slot(now, whose=SID)
    assert abs((next_ - other).total_seconds()) >= 4 * 3600 and next_.minute % 15 and next_ >= now + H
    assert RUN.slot_h(now, whose=SID) == round((next_ - now).total_seconds() / 3600, 2) and led("odd_minute")


@pytest.mark.parametrize("now", [dt.datetime(2026, 12, 16, 6, 0, tzinfo=UTC), dt.datetime(2026, 12, 31, 20, 0, tzinfo=UTC)])
def test_a_long_films_hour_is_odd_keeps_the_lead_after_the_upload_and_reads_back_the_same(now, setting):
    from whatifs import comicfilm as CF
    setting("ODD_MINUTE_ON", "FALSE"); plain = core.parse_iso(CF.publish_slot(now, but="CFK27"))
    setting("ODD_MINUTE_ON", "TRUE"); got = core.parse_iso(CF.publish_slot(now, but="CFK27"))
    assert got == RH.planned(plain, "CFK27") and got.minute % 15 and got >= now + CF.HD_LEAD_H * H
    assert CF._next_free(core.iso(got), now, "CFK27") == core.iso(got)      # the hour it has been given is the hour it keeps


def test_the_card_of_a_short_waits_to_no_quarter_mark(monkeypatch):
    monkeypatch.setattr(RH, "now_utc", lambda: T0)
    for h in (1.0, 2.25, 6.5, 24.0):
        end = T0 + dt.timedelta(hours=RH.card_h(h, SID)); assert end.minute % 15 and end >= T0 + dt.timedelta(hours=h)
    assert RH.card_h(1.1, SID) == 1.1


def test_the_judge_jobs_output_stays_as_it_was_when_nothing_is_due(capsys):
    assert RH.work(T0) == [] and capsys.readouterr().out == ""


def test_the_odd_minute_line_reaches_the_row_of_the_post(film):
    short(film, platforms=("youtube",)); RH.noted(SID, RH.planned(T0, SID), T0); RH.released(SID, "youtube", REL.DONE, T0)
    assert "odd minute: planned for 30 Dec 18:0" in rec("youtube")["reach"]


# ------------------------------------------------------------------ 4. hashtags later
def test_only_the_hashtag_lines_are_held_back(setting):
    tx = {"youtube": {"title": "T #1", "description": "Room #1 is shut.\nWords.\n#whatif #moon", "tags": ["whatif"]}, "instagram": {"caption": "a\n#a"}, "facebook": {"description": "b\n\n#b #c"}}
    got = RH.held(tx)
    assert got["youtube"] == {"title": "T #1", "description": "Room #1 is shut.\nWords.", "tags": ["whatif"]} and got["instagram"]["caption"] == "a" and got["facebook"]["description"] == "b"
    setting("HASHTAGS_AFTER_H", "0"); assert RH.held(tx) == tx


def test_hashtags_come_after_three_days_at_the_end_and_nothing_else_moves(film):
    short(film, platforms=("youtube",), when=dt.datetime(2026, 12, 31, 22, 0, tzinfo=UTC)); vid = f"FAKE_{SID}.mp4"; before = PUB.yt_read(vid); was = post_of()
    assert "#" not in before["description"] and before["tags"]
    due = dt.datetime(2027, 1, 3, 22, 0, tzinfo=UTC)          # 72 hours later: another day, month and year
    assert RH.add_hashtags(due - M) == [] and PUB.yt_read(vid) == before
    assert RH.add_hashtags(due) == [SID]
    after = PUB.yt_read(vid)
    assert after["description"] == before["description"] + "\n" + " ".join(RH._todays_tags(RH_row())) and after["title"] == before["title"] and after["tags"] == before["tags"]
    assert RH.add_hashtags(due + H) == [] and PUB.yt_read(vid) == after and led("hashtags|youtube") == ["added"] and post_of() == was
    assert "hashtags added" in rec("youtube")["reach"]


def RH_row(sid=SID): return REL._short_row(sid)


@pytest.mark.parametrize("step", ["records_unreadable", "look_silent", "add_raises", "add_refused", "record_not_written", "quota"])
def test_hashtags_that_break_leave_the_post_as_it_was_and_come_once_later(film, monkeypatch, step, setting):
    short(film, platforms=("youtube",)); vid = f"FAKE_{SID}.mp4"; before = PUB.yt_read(vid); was = post_of(); due = T0 + 73 * H
    undo = None
    with _patched() as m:
        if step == "records_unreadable": m.setattr(RH, "_read", boom)
        elif step == "look_silent": PUB.FAKE_FAULTS["youtube"] = {"look_fail": True}
        elif step == "add_raises": m.setattr(PUB, "yt_add_hashtags", boom)
        elif step == "add_refused": PUB.FAKE_FAULTS["youtube"] = {"refuse": ("description",)}
        elif step == "record_not_written": undo = break_write(m, "Feature_Ledger", feature="hashtags|youtube")
        elif step == "quota": setting("YT_QUOTA_RESERVE", "999999")
        RH.tick(due)
        assert post_of() == was
        if step != "record_not_written": assert PUB.yt_read(vid) == before
    if undo: undo()
    PUB.FAKE_FAULTS.clear(); setting("YT_QUOTA_RESERVE", "1900")
    RH.add_hashtags(due + 7 * H); RH.add_hashtags(due + 14 * H)
    text = PUB.yt_read(vid)["description"]
    assert text.startswith(before["description"]) and sum(l.startswith("#") for l in text.splitlines()) == 1 and post_of() == was


def test_hashtags_youtube_keeps_refusing_are_given_up(film):
    short(film, platforms=("youtube",)); PUB.FAKE_FAULTS["youtube"] = {"refuse": ("description",)}
    for k in range(12): RH.add_hashtags(T0 + 73 * H + k * 7 * H)
    assert led("hashtags|youtube") == ["tried"] * 7 + ["gave_up"] and "hashtags not added" in rec("youtube")["reach"]


def test_a_film_that_went_up_with_hashtags_or_was_posted_by_a_person_is_never_written_to(film, setting):
    setting("HASHTAGS_AFTER_H", "0"); short(film, platforms=("youtube",)); setting("HASHTAGS_AFTER_H", "72")
    before = PUB.yt_read(f"FAKE_{SID}.mp4"); assert "#" in before["description"]
    assert RH.add_hashtags(T0 + 80 * H) == []
    short(film, sid="SHHAND", platforms=("youtube",)); REL._save("SHHAND", "youtube", T0, note=REL.PUT_UP)
    assert RH.add_hashtags(T0 + 80 * H) == [] and "#" not in PUB.yt_read("FAKE_SHHAND.mp4")["description"]
    assert PUB.yt_add_hashtags("FAKE_SHHAND.mp4", ["#x"]) == "person"


def test_a_real_release_holds_the_hashtags_back_on_all_three_and_a_later_pass_sees_no_drift(monkeypatch, setting):
    from tests.test_v12_release import _short, _shipped_cells, NOW
    monkeypatch.setattr(DOOR, "LEGACY", True); _shipped_cells(setting); _short(monkeypatch, setting, "SHK27REL")
    got = {p: json.loads(rec(p, "SHK27REL")["sent"]) for p in REL.PLATFORMS}
    assert "#" not in got["youtube"]["snippet"]["description"] and got["youtube"]["snippet"]["tags"] and "#" not in got["instagram"]["caption"] and "#" not in got["facebook"]["description"]
    assert all(rec(p, "SHK27REL")["state"] == REL.DONE for p in REL.PLATFORMS), [rec(p, "SHK27REL")["note"] for p in REL.PLATFORMS]
    assert led("live|instagram", "SHK27REL") and led("live|facebook", "SHK27REL")
    setting("HASHTAGS_AFTER_H", "0")                              # turned off while a record is still open: its words are the ones that went up
    for p in REL.PLATFORMS: REL._save("SHK27REL", p, NOW, state=REL.OPEN, checked="")
    REL.short("SHK27REL", now=NOW + H)
    assert all(rec(p, "SHK27REL")["state"] == REL.DONE for p in REL.PLATFORMS), [rec(p, "SHK27REL")["note"] for p in REL.PLATFORMS]
    assert "#" not in json.loads(rec("youtube", "SHK27REL")["sent"])["snippet"]["description"]


def test_a_help_that_breaks_at_the_send_changes_nothing_about_the_post(monkeypatch, setting):
    from tests.test_v12_release import _short, _shipped_cells
    monkeypatch.setattr(DOOR, "LEGACY", True); _shipped_cells(setting); monkeypatch.setattr(RH, "strip_tags", boom); monkeypatch.setattr(RH, "_put", boom); monkeypatch.setattr(RH, "_read", boom)
    _short(monkeypatch, setting, "SHK27BRK")
    assert all(rec(p, "SHK27BRK")["state"] == REL.DONE for p in REL.PLATFORMS) and "#" in json.loads(rec("youtube", "SHK27BRK")["sent"])["snippet"]["description"]


def test_a_restored_sheet_asks_the_platforms_for_the_caption_with_and_without_hashtags():
    src = inspect.getsource(REL._there)
    assert "REACH.strip_tags" in src and "said +" in src


# ------------------------------------------------------------------ 1. the own story
def test_the_story_ends_before_the_answer_and_is_15_to_30_seconds():
    row = {"id": SID, "line_map": json.dumps(LINES), "sec": 40}
    end = RH.story_end(row, 40.0)
    assert end == 26.75 and end < RH.answer_at(row, 40.0) == 34.0
    early = json.dumps([[0, 6, 0, "", False, "a"], [13, 20, 1, "", False, "the answer"]])
    assert RH.story_end({"id": SID, "line_map": early}, 30.0) is None
    assert RH.story_end({"id": SID, "line_map": ""}, 40.0) == 24.0 and RH.story_end({"id": SID, "line_map": "junk"}, 20.0) is None
    scene = {"id": SID, "slate": "story:L1.2", "turns": "story_scene_of=L1;story_scene=2", "line_map": json.dumps(LINES)}
    assert RH.answer_at(scene, 40.0) == 20.0                     # a scene ends on its answer, at most one line after it


def test_a_storys_answer_is_the_beat_that_answers_its_question():
    beat = lambda say: {"shots": [{"seconds": 8.0}], "lines": [{"say": say}]}
    paper = {"beats": [beat("one two"), beat("three four"), beat("The key was in her hand."), beat("six"), beat("seven")], "one_question": {"answered": 3}}
    core.store().append("Stories", [{"kind": "story", "id": "x", "short_id": SID, "json": json.dumps(paper)}])
    row = {"id": SID, "slate": "story:x", "line_map": json.dumps([[0, 7, 0, "", False, "one two"], [8, 15, 1, "", False, "three four"], [18.5, 22, 2, "", False, "The key was in her hand."], [33, 39, 3, "", False, "seven"]])}
    assert RH.answer_at(row, 40.0) == 16.0 and RH.story_end(row, 40.0) == 15.25


def _probe(path, stream, keys):
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", stream, "-show_entries", f"stream={keys}", "-of", "json", path], capture_output=True, text=True, check=True).stdout
    return json.loads(out)["streams"][0]


def test_the_story_file_is_new_upright_h264_with_48k_sound_and_names_no_tool(film, tmp_path):
    a, b = str(tmp_path / "ig.mp4"), str(tmp_path / "fb.mp4")
    RH.story_cut(film, a, 26.75, "instagram", 30.0); RH.story_cut(film, b, 26.75, "facebook", 30.0)
    v, au = _probe(a, "v:0", "codec_name,width,height,r_frame_rate,duration"), _probe(a, "a:0", "codec_name,sample_rate")
    assert (v["codec_name"], v["width"], v["height"], v["r_frame_rate"], au["codec_name"], au["sample_rate"]) == ("h264", 1080, 1920, "30/1", "aac", "48000")
    assert 15 <= float(v["duration"]) <= 30 and REL.sha(a) != REL.sha(b) != REL.sha(film)
    assert b"x264 - core" not in open(a, "rb").read() and b"Lavf" not in open(a, "rb").read()


def test_each_live_reel_gets_one_story_and_a_second_run_adds_none(film):
    short(film); was = post_of()
    RH.work(T0 + H); RH.work(T0 + 2 * H); job(T0 + 3 * H)
    ig, fb = stories()
    assert len(ig) == len(fb) == 1 and ig[0]["sent"]["is_ai_generated"] == "true" == fb[0]["sent"]["is_ai_generated"] and post_of() == was
    assert led("story|instagram") == led("story|facebook") == ["try", "sending", "out"] and "own story out" in rec("instagram")["reach"] and "own story out" in rec("facebook")["reach"]


@pytest.mark.parametrize("step", ["records_unreadable", "claim_not_written", "try_not_written", "master_unreadable", "ffmpeg", "container", "page", "sending_not_written",
                                  "answer_lost", "out_not_written", "door"])
def test_a_story_that_breaks_at_any_step_leaves_the_post_and_never_goes_twice(film, monkeypatch, step):
    short(film); was = post_of(); undo = None
    with _patched() as m:
        if step == "records_unreadable": m.setattr(RH, "_read", boom)
        elif step == "claim_not_written": undo = break_write(m, "Feature_Ledger", feature="story|", status="claim")
        elif step == "try_not_written": undo = break_write(m, "Feature_Ledger", feature="story|", status="try")
        elif step == "master_unreadable": m.setattr(REL, "master", boom)
        elif step == "ffmpeg": m.setattr(RH, "story_cut", boom)
        elif step == "container": PUB.FAKE_FAULTS.update(instagram={"make_fail": True}, facebook={"make_fail": True})
        elif step == "page": m.setattr(PUB, "fb_story", boom); m.setattr(PUB, "ig_publish", boom)
        elif step == "sending_not_written": undo = break_write(m, "Feature_Ledger", feature="story|", status="sending")
        elif step == "answer_lost": PUB.FAKE_FAULTS.update(instagram={"publish_lost": True}, facebook={"publish_lost": True})
        elif step == "out_not_written": undo = break_write(m, "Feature_Ledger", feature="story|", status="out")
        elif step == "door": DOOR.record(SID, "fail")
        job(T0 + H)
        assert post_of() == was
        if step == "sending_not_written": assert stories() == ([], [])      # not on record = never published
    if undo: undo()
    PUB.FAKE_FAULTS.clear()
    for k in (2, 3, 4, 5, 30): job(T0 + k * H)
    ig, fb = stories()
    assert len(ig) <= 1 and len(fb) <= 1 and post_of() == was
    if step not in ("door", "page"): assert len(ig) == 1 and len(fb) == 1
    if step == "answer_lost": assert led("story|instagram")[-1] == led("story|facebook")[-1] == "out"      # asked, found, never sent again


def test_a_platform_that_never_says_is_left_alone_after_a_day(film, monkeypatch, setting):
    setting("SECOND_OPENING_ON", "FALSE"); short(film, platforms=("instagram",)); monkeypatch.setattr(PUB, "ig_publish", lambda cid: (_ for _ in ()).throw(PUB.Unsure("no answer"))); monkeypatch.setattr(PUB, "ig_container", lambda cid: "")
    job(T0 + H); calls = []
    monkeypatch.setattr(PUB, "ig_publish", lambda cid: calls.append(cid))
    for k in (2, 10, 26, 30): job(T0 + k * H)
    assert not calls and led("story|instagram") == ["try", "sending", "gave_up"] and "never said" in rec("instagram")["reach"]


def test_a_container_still_being_worked_on_is_published_later_and_only_once(film):
    short(film, platforms=("instagram",)); PUB.FAKE_FAULTS["instagram"] = {"processing": True}
    job(T0 + H); assert led("story|instagram") == ["try", "made"] and not stories()[0]
    cid = os.path.basename(glob.glob(os.path.join(core.WORK, "_platform", "igcontainer_*.json"))[0])[len("igcontainer_"):-5]
    PUB.FAKE_FAULTS.clear(); PUB._fake_put("igcontainer", cid, status="FINISHED")
    RH.tick(T0 + 2 * H); job(T0 + 3 * H)
    assert len(stories()[0]) == 1 and led("story|instagram") == ["try", "made", "resume", "sending", "out"]


def test_two_runs_at_once_make_one_story(film):
    short(film, platforms=("instagram",))
    RH._put(SID, "story|instagram", "claim", T0 + H, mark="the-other-run")
    RH.work(T0 + H); assert not stories()[0]
    RH.work(T0 + 2 * H); assert len(stories()[0]) == 1          # the other wrote nothing for half an hour: it is dead


def test_no_story_while_paused_switched_off_late_or_refused(film, setting):
    short(film)
    for cell, value in (("PAUSED", "TRUE"), ("OWN_STORY_ON", "FALSE")):
        setting(cell, value); job(T0 + H); assert stories() == ([], [])
        setting(cell, "FALSE" if cell == "PAUSED" else "TRUE")
    RH.work(T0 + 49 * H); assert stories() == ([], [])
    core.store().update("Specials", "id", SID, {"status": "HELD (his word: no)"}); RH.work(T0 + H); assert stories() == ([], [])


def test_the_clock_cuts_nothing_and_starts_one_job_that_has_ffmpeg_never_beside_another_run(film, monkeypatch, setting):
    from whatifs import judgejob as JJ, builds as BLD, manage as MG
    short(film); sent = []; runs = [{"status": "queued"}]
    monkeypatch.setattr(RH, "story_cut", boom); monkeypatch.setattr(BLD, "dispatch", lambda wf, inputs: sent.append((wf, inputs)) or True)
    monkeypatch.setattr(MG, "_gh", lambda url: {"workflow_runs": runs})
    RH.tick(T0 + H); assert not sent
    runs[:] = [{"status": "completed"}]; setting("SHORTS_LAST_DISPATCH", core.iso(T0 + H - 5 * M)); RH.tick(T0 + H); assert not sent
    setting("SHORTS_LAST_DISPATCH", ""); RH.tick(T0 + H); RH.tick(T0 + H + 30 * M)
    assert sent == [("special.yml", {"kind": "judge"})] and stories() == ([], [])


# ------------------------------------------------------------------ 5. the second opening
def _md5(path, *a): return subprocess.run(["ffmpeg", "-v", "error", "-i", path, *a, "-f", "md5", "-"], capture_output=True, text=True, check=True).stdout.strip()


def _frames(path):
    import cv2
    cap = cv2.VideoCapture(path); out = []
    while True:
        ok, f = cap.read()
        if not ok: break
        out.append(cv2.resize(f, (90, 160)).astype("float32"))
    cap.release(); return out


def test_the_second_opening_changes_only_the_first_picture_and_not_one_byte_of_sound(film, tmp_path):
    out = str(tmp_path / "second.mp4"); at = RH.strong_moment(film, {"id": SID, "line_map": json.dumps(LINES)}, 40.0)
    assert 3.0 <= at <= 34.0 - RH.HEAD_S                        # later than the opening and wholly before the answer
    RH.second_cut(film, out, at, 30.0)
    assert _md5(out, "-map", "0:a", "-c", "copy") == _md5(film, "-map", "0:a", "-c", "copy")
    a, b = _frames(film), _frames(out); n = round(RH.HEAD_S * 30); k = round(at * 30)
    assert len(a) == len(b) and 1.0 <= n / 30 <= 1.3
    diff = lambda x, y: float(abs(x - y).mean())
    assert all(diff(b[i], a[k + i]) < 8 for i in range(n)) and all(diff(b[i], a[i]) < 8 for i in range(n, len(a)))
    assert max(diff(b[i], a[i]) for i in range(n)) > 8


def test_one_trial_reel_a_day_after_a_normal_reel_and_no_other_post(film):
    short(film); was = post_of()
    RH.work(T0 + 23 * H); assert not trials()
    RH.work(T0 + 25 * H); RH.work(T0 + 26 * H); job(T0 + 50 * H)
    got = trials()
    assert len(got) == 1 and json.loads(got[0]["sent"]["trial_params"]) == {"graduation_strategy": "MANUAL"} and "share_to_feed" not in got[0]["sent"] and got[0]["sent"]["is_ai_generated"] == "true"
    assert got[0]["sent"]["caption"] == json.loads(rec("instagram")["sent"])["caption"] and post_of() == was and "second opening out" in rec("instagram")["reach"]
    assert len(posts("instagram")) == 1 and len(posts("facebook")) == 1


def test_a_trial_reel_gets_no_second_opening(film, setting):
    short(film, platforms=("instagram",)); REL._save(SID, "instagram", T0, sent=PUB.ig_reel_params("c", trial="SS_PERFORMANCE"))
    RH.work(T0 + 25 * H); assert not trials() and core.S("IG_TRIAL_REELS_ON") == core.DEFAULTS["IG_TRIAL_REELS_ON"][0] or not trials()


def test_instagram_refusing_trial_reels_is_noted_and_left_for_thirty_days(film):
    short(film, platforms=("instagram",)); was = post_of(); PUB.FAKE_FAULTS["instagram"] = {"refuse_trial": True}
    RH.work(T0 + 25 * H)
    assert not trials() and "refused a Trial Reel" in rec("instagram")["reach"] and post_of() == was and len(posts("instagram")) == 1
    PUB.FAKE_FAULTS.clear()
    short(film, sid="SHK27B", when=T0 + 10 * D, platforms=("instagram",)); RH.work(T0 + 11 * D + H); assert not trials()
    short(film, sid="SHK27C", when=T0 + 31 * D, platforms=("instagram",)); RH.work(T0 + 32 * D + 2 * H); assert len(trials()) == 1


@pytest.mark.parametrize("step", ["try_not_written", "ffmpeg", "container", "sending_not_written", "answer_lost", "out_not_written"])
def test_a_second_opening_that_breaks_leaves_the_post_and_never_goes_twice(film, monkeypatch, step, setting):
    setting("OWN_STORY_ON", "FALSE"); short(film, platforms=("instagram",)); was = post_of(); undo = None
    with _patched() as m:
        if step == "try_not_written": undo = break_write(m, "Feature_Ledger", feature="second|", status="try")
        elif step == "ffmpeg": m.setattr(RH, "second_cut", boom)
        elif step == "container": PUB.FAKE_FAULTS["instagram"] = {"make_fail": True}
        elif step == "sending_not_written": undo = break_write(m, "Feature_Ledger", feature="second|", status="sending")
        elif step == "answer_lost": PUB.FAKE_FAULTS["instagram"] = {"publish_lost": True}
        elif step == "out_not_written": undo = break_write(m, "Feature_Ledger", feature="second|", status="out")
        job(T0 + 25 * H); assert post_of() == was
        if step == "sending_not_written": assert not trials()
    if undo: undo()
    PUB.FAKE_FAULTS.clear()
    for k in (27, 29, 31): job(T0 + k * H)
    assert len(trials()) == 1 and post_of() == was


# ------------------------------------------------------------------ 3. the wake
def wake_short(film, views=3, **k):
    row = short(film, platforms=("youtube",), **k); few(views, row["id"]); return row


def test_a_stuck_short_goes_private_and_comes_back_with_its_second_title_once_in_its_life(film, monkeypatch):
    titles = []; monkeypatch.setattr(PUB, "yt_set_title", lambda vid, t: titles.append(t) or True)
    wake_short(film); was = post_of()
    assert RH.wake(T0 + 25 * H) == SID and privacy() == "private" and RH.waking(f"FAKE_{SID}.mp4")
    RH.restore(T0 + 25 * H + 2 * M); assert privacy() == "private"          # not before five minutes
    RH.restore(T0 + 25 * H + 30 * M); assert privacy() == "public" and titles == [RH.second_title(RH_row(), RH_row()["title"])] and titles[0]
    RH.restore(T0 + 26 * H); assert led("wake|youtube")[-1] == "back" and not RH.waking() and PUB.yt_read(f"FAKE_{SID}.mp4")["ai"] is True
    assert RH.wake(T0 + 60 * H) == "" and privacy() == "public" and len(titles) == 1 and post_of() == was
    assert "woken: 3 views" in rec("youtube")["reach"] and "public again" in rec("youtube")["reach"]


def test_one_a_day(film):
    wake_short(film); wake_short(film, sid="SHK27B")
    first = RH.wake(T0 + 25 * H); RH.restore(T0 + 26 * H); RH.restore(T0 + 27 * H)
    assert first and RH.wake(T0 + 40 * H) == ""
    second = RH.wake(T0 + 50 * H); assert second and second != first


@pytest.mark.parametrize("why", ["views", "young", "old", "private", "unlisted", "claimed", "blocked", "adult", "rejected", "kids", "claim_card", "strike_card", "found_card",
                                 "person", "by_hand", "his_word", "judge", "paused", "switch", "locked", "quota", "no_count", "hd_blocked", "unreadable"])
def test_what_is_never_woken(film, why, setting, monkeypatch):
    wake_short(film, views=10 if why == "views" else 3); vid = f"FAKE_{SID}.mp4"; now = T0 + {"young": 23, "old": 73}.get(why, 25) * H
    fields = {"claimed": {"licensed": True}, "blocked": {"blocked": True}, "adult": {"adult": True}, "rejected": {"upload": "rejected", "rejected": "claim"}, "kids": {"kids": True},
              "unlisted": {"privacy": "unlisted"}, "no_count": {"views": None}}
    cards = {"claim_card": f"film_changed|{vid}|claim", "strike_card": f"risk_lock|strike|{vid}", "found_card": f"copyright_claim|{vid}"}
    if why in fields: PUB.FAKE_FAULTS["youtube"]["video"] = {vid: fields[why]}
    elif why in cards: core.store().append("Owner_Actions", [{"id": "A1", "kind": "film_changed", "status": "ANSWERED", "dedupe_key": cards[why]}])
    elif why == "private": PUB.yt_set_privacy(vid, "private")
    elif why == "person": REL._save(SID, "youtube", T0, note=REL.PUT_UP)
    elif why == "by_hand": DOOR.record_hand(SID, vid)
    elif why == "his_word": core.store().update("Specials", "id", SID, {"status": "HELD (his word: no)"})
    elif why == "judge": DOOR.record(SID, "fail")
    elif why == "paused": setting("PAUSED", "TRUE")
    elif why == "switch": setting("SHORT_WAKE_ON", "FALSE")
    elif why == "locked": setting("UPLOAD_LOCK", "on")
    elif why == "quota": setting("YT_QUOTA_RESERVE", "999999")
    elif why == "hd_blocked": core.store().append("HD_Wait", [{"vid": vid, "kind": "short", "state": "BLOCKED"}])
    elif why == "unreadable": monkeypatch.setattr(RH, "_marked", lambda sid, v: True)
    before = privacy()
    assert RH.wake(now) == "" and privacy() == before and "taking" not in led("wake|youtube")


@pytest.mark.parametrize("stop", ["paused", "switch_off", "locked", "nothing"])
def test_a_crash_right_after_private_comes_back_public_also_while_paused(film, monkeypatch, setting, stop):
    wake_short(film)
    real = PUB.yt_set_privacy
    class Died(BaseException): pass
    def dies(vid, p):
        real(vid, p)
        raise Died()                                                     # the machine is gone: nothing after the call was written
    with _patched() as m:
        m.setattr(PUB, "yt_set_privacy", dies)
        with pytest.raises(Died): RH.wake(T0 + 25 * H)
    assert privacy() == "private" and led("wake|youtube") == ["taking"]
    if stop == "paused": setting("PAUSED", "TRUE")
    elif stop == "switch_off": setting("SHORT_WAKE_ON", "FALSE")
    elif stop == "locked": setting("UPLOAD_LOCK", "on")
    RH.restore(T0 + 26 * H); assert privacy() == "public"
    RH.restore(T0 + 27 * H); assert led("wake|youtube")[-1] == "back"


@pytest.mark.parametrize("step", ["records_unreadable", "look_silent", "taking_not_written", "cell_not_written", "private_raises", "private_lost", "private_refused", "down_not_written"])
def test_a_wake_that_breaks_on_the_way_down_never_leaves_a_private_short(film, monkeypatch, step):
    wake_short(film); was = post_of(); undo = None; real = PUB.yt_set_privacy; real_set = RH.set_setting
    def lost(vid, p):
        real(vid, p)
        raise RuntimeError("planted: the answer was lost")
    with _patched() as m:
        if step == "records_unreadable": m.setattr(REL, "records", boom)
        elif step == "look_silent": PUB.FAKE_FAULTS["youtube"]["look_fail"] = True
        elif step == "taking_not_written": undo = break_write(m, "Feature_Ledger", feature="wake|youtube", status="taking")
        elif step == "cell_not_written": m.setattr(RH, "set_setting", boom)
        elif step == "private_raises": m.setattr(PUB, "yt_set_privacy", boom)
        elif step == "private_lost": m.setattr(PUB, "yt_set_privacy", lost)
        elif step == "private_refused": PUB.FAKE_FAULTS["youtube"]["refuse"] = ("privacy",)
        elif step == "down_not_written": undo = break_write(m, "Feature_Ledger", feature="wake|youtube", status="down")
        RH.tick(T0 + 25 * H)
        if step in ("records_unreadable", "look_silent", "taking_not_written", "cell_not_written", "private_raises", "private_refused"): assert privacy() == "public"
    if undo: undo()
    PUB.FAKE_FAULTS["youtube"].pop("look_fail", None); PUB.FAKE_FAULTS["youtube"].pop("refuse", None)
    for k in (26, 27, 28): RH.restore(T0 + k * H)
    assert privacy() == "public" and post_of() == was
    if led("wake|youtube"): assert led("wake|youtube")[-1] == "back" and not RH.waking()


@pytest.mark.parametrize("step", ["records_unreadable", "record_tab_gone_for_good", "look_silent", "title", "restoring_not_written", "public_raises", "public_refused", "public_lost",
                                  "public_not_written", "back_not_written", "door_unreadable", "month_full"])
def test_a_wake_that_breaks_on_the_way_back_ends_public(film, monkeypatch, step):
    wake_short(film); assert RH.wake(T0 + 25 * H) == SID and privacy() == "private"
    undo = None; real = PUB.yt_set_privacy
    def lost(vid, p):
        real(vid, p)
        raise RuntimeError("planted: the answer was lost")
    with _patched() as m:
        if step == "records_unreadable": m.setattr(RH, "_read", boom)
        elif step == "record_tab_gone_for_good": m.setattr(RH, "_read", boom); m.setattr(RH, "_put", boom)
        elif step == "look_silent": PUB.FAKE_FAULTS["youtube"]["look_fail"] = True
        elif step == "title": m.setattr(PUB, "yt_set_title", boom)
        elif step == "restoring_not_written": undo = break_write(m, "Feature_Ledger", feature="wake|youtube", status="restoring")
        elif step == "public_raises": m.setattr(PUB, "yt_set_privacy", boom)
        elif step == "public_refused": PUB.FAKE_FAULTS["youtube"]["refuse"] = ("privacy",)
        elif step == "public_lost": m.setattr(PUB, "yt_set_privacy", lost)
        elif step == "public_not_written": undo = break_write(m, "Feature_Ledger", feature="wake|youtube", status="public")
        elif step == "back_not_written": undo = break_write(m, "Feature_Ledger", feature="wake|youtube", status="back")
        elif step == "door_unreadable": m.setattr(DOOR, "may_go_public", boom); m.setattr(DOOR, "verdict", boom)
        elif step == "month_full": m.setattr(DOOR, "month_full", lambda *a, **k: "the month's shorts are all out")
        RH.restore(T0 + 26 * H); RH.restore(T0 + 27 * H)
    if undo: undo()
    PUB.FAKE_FAULTS["youtube"].pop("look_fail", None); PUB.FAKE_FAULTS["youtube"].pop("refuse", None)
    for k in (28, 29, 30): RH.restore(T0 + k * H)
    assert privacy() == "public" and not RH.waking() and led("wake|youtube")[-1] == "back"


def test_a_short_that_stays_private_is_told_once(film):
    wake_short(film); RH.wake(T0 + 25 * H); PUB.FAKE_FAULTS["youtube"]["refuse"] = ("privacy",)
    for k in (26, 28, 29, 30): RH.restore(T0 + k * H)
    cards = [r for r in core.store().rows("Owner_Actions") if r["dedupe_key"] == f"uploads_private|wake|{SID}"]
    assert len(cards) == 1 and "studio.youtube.com" in cards[0]["text"] and privacy() == "private"
    PUB.FAKE_FAULTS["youtube"].pop("refuse"); RH.restore(T0 + 31 * H); RH.restore(T0 + 32 * H)
    assert privacy() == "public" and not [r for r in core.store().rows("Owner_Actions") if r["dedupe_key"] == f"uploads_private|wake|{SID}" and r["status"] == "OPEN"]


def test_the_quota_being_used_up_waits_and_then_brings_it_back(film, monkeypatch):
    from whatifs import drift as DR
    wake_short(film); RH.wake(T0 + 25 * H)
    with _patched() as m:
        m.setattr(DR, "yt_exceeded", lambda b, now=None: True); calls = []; m.setattr(PUB, "yt_set_privacy", lambda *a: calls.append(a))
        RH.restore(T0 + 26 * H); assert not calls and privacy() == "private"
    RH.restore(T0 + 27 * H); assert privacy() == "public"


def test_a_release_pass_never_takes_a_woken_short_for_the_lock(film, monkeypatch, setting):
    from whatifs import launch as LA
    wake_short(film); REL._save(SID, "youtube", T0, state=REL.OPEN)
    assert RH.wake(T0 + 25 * H) == "" and privacy() == "public"          # an open record is still read by Publishing: not woken
    REL._save(SID, "youtube", T0, state=REL.DONE); assert RH.wake(T0 + 25 * H) == SID
    locked = []; monkeypatch.setattr(LA, "lock_detected", lambda *a: locked.append(a))
    REL._youtube(RH_row(), "", "d" * 64, "", REL.texts(RH_row()), rec("youtube"), T0 + 25 * H)
    assert not locked and core.S("UPLOAD_LOCK") == "off"


def test_an_old_record_never_opens_a_short_a_person_closed_weeks_later(film, monkeypatch):
    wake_short(film); RH.wake(T0 + 25 * H)
    with _patched() as m:
        break_write(m, "Feature_Ledger", feature="wake|youtube", status="back")          # the closing row never gets written
        RH.restore(T0 + 26 * H); RH.restore(T0 + 27 * H)
    assert privacy() == "public"
    PUB.yt_set_privacy(f"FAKE_{SID}.mp4", "private")
    RH.restore(T0 + 40 * D)
    assert privacy() == "private" and led("wake|youtube")[-1] == "left"


def test_a_log_tab_put_back_to_an_older_copy_makes_no_second_story_second_opening_or_wake(film):
    short(film); few(3); RH.work(T0 + H); RH.work(T0 + 25 * H); assert RH.wake(T0 + 25 * H) == SID; RH.restore(T0 + 26 * H); RH.restore(T0 + 27 * H)
    st = core.store(); st.replace("Feature_Ledger", [r for r in st.rows("Feature_Ledger") if not (r.get("stage") == "reach" and not r["feature"].startswith("live|"))])
    RH.work(T0 + 30 * H); assert RH.wake(T0 + 60 * H) == ""
    ig, fb = stories(); assert len(ig) == len(fb) == 1 and len(trials()) == 1


def test_the_wake_keeps_the_ai_declaration(film, monkeypatch):
    wake_short(film); vid = f"FAKE_{SID}.mp4"; RH.wake(T0 + 25 * H); put = []
    assert RH._declares(SID) is True
    PUB.FAKE_FAULTS["youtube"]["video"] = {vid: {"ai": False}}          # YouTube dropped the field with the privacy change
    monkeypatch.setattr(PUB, "yt_set_label", lambda v, on=True: put.append((v, on)) or True)
    RH.restore(T0 + 26 * H); assert (vid, True) in put


@pytest.mark.parametrize("what", ["his_word", "judge", "person_unlisted"])
def test_a_short_stopped_or_changed_while_it_is_down_is_not_opened(film, what):
    wake_short(film); RH.wake(T0 + 25 * H); vid = f"FAKE_{SID}.mp4"
    if what == "his_word": core.store().update("Specials", "id", SID, {"status": "HELD (his word: no)"})
    elif what == "judge": DOOR.record(SID, "fail")
    else: PUB.FAKE_FAULTS["youtube"]["video"] = {vid: {"privacy": "unlisted"}}
    RH.restore(T0 + 26 * H)
    assert privacy() == "private" and led("wake|youtube")[-1] == "left" and not RH.waking()


def test_the_clock_brings_it_back_first_and_the_watchers_leave_it_alone(film, monkeypatch, setting):
    from whatifs import manage as MG, shown as SHOWN, quietday as QD
    wake_short(film); RH.wake(T0 + 25 * H); vid = f"FAKE_{SID}.mp4"
    assert SHOWN._public((SID, vid, T0, "short"), {"status": {"privacyStatus": "private"}}, T0 + 25 * H) == ("later",) and privacy() == "private"
    assert QD._alive(T0 + 25 * H).startswith("a woken Short")
    order = []; monkeypatch.setattr(RH, "restore", lambda *a: order.append("restore")); monkeypatch.setattr(MG, "kill_check", lambda: order.append("kill"))
    MG.light_pass(); assert order == ["restore", "kill"]
    src = inspect.getsource(MG.tick); assert src.index("REACH.restore()") < src.index("kill_check()") < src.index("if paused():") < src.index("REACH.tick()")


def test_the_real_tick_restores_a_woken_short_while_paused(film, setting):
    from whatifs import manage as MG
    now = core.now_utc(); wake_short(film, when=now - 26 * H); assert RH.wake(now - H) == SID and privacy() == "private"
    setting("PAUSED", "TRUE")
    MG.tick(); assert privacy() == "public"


def test_a_wake_stamped_in_the_future_is_not_left_private_for_ever(film):
    wake_short(film); assert RH.wake(T0 + 25 * H) == SID
    RH.restore(T0 + 20 * H); assert privacy() == "public"          # the machine that restores has a clock five hours behind the one that wrote it


# ------------------------------------------------------------------ an old Sheet, the switches, the painted road
def test_an_old_sheet_without_the_new_cells_runs_on_the_shipped_values(film):
    new = ("OWN_STORY_ON", "ODD_MINUTE_ON", "SHORT_WAKE_ON", "SHORT_WAKE_VIEWS", "SHORT_WAKE_OPEN", "HASHTAGS_AFTER_H", "SECOND_OPENING_ON")
    st = core.store(); st.replace("Settings", [r for r in st.rows("Settings") if r.get("key") not in new]); core.settings(refresh=True)
    assert RH._on("story") and RH._on("second") and RH.hashtags_h() == 72.0 and RH.planned(T0, SID) != T0 and not RH.waking()
    for r in st.d["Release_Sheet"]: r.pop("reach", None)
    wake_short(film); assert RH.wake(T0 + 25 * H) == SID; RH.restore(T0 + 26 * H); assert privacy() == "public"


def test_the_decided_list_and_the_book_know_the_new_switches():
    from whatifs import decided as DC, cellmoves as CM
    assert DC.guard_switches() is True and {"OWN_STORY_ON", "SHORT_WAKE_ON", "SECOND_OPENING_ON"} <= {e["id"] for e in DC.load()} and "ODD_MINUTE_ON" in DC.NO_TRACE_NEEDED
    book = json.load(open(os.path.join(os.path.dirname(__file__), "data", "standards.json"), encoding="ascii"))["cells"]
    for k in ("OWN_STORY_ON", "ODD_MINUTE_ON", "SHORT_WAKE_ON", "SECOND_OPENING_ON", "HASHTAGS_AFTER_H", "SHORT_WAKE_VIEWS", "SHORT_WAKE_OPEN"): assert book[k][-1] == CM.sign(core.DEFAULTS[k][0])


def test_the_painted_roads_finished_files_go_through_shorts2_clean(film, tmp_path):
    from whatifs import comicfilm as CF
    ref = CF._phone_copy(film, "phone.mp4", 40.0, str(tmp_path)); data = open(os.path.join(PUB._fake_drive(), ref[6:]), "rb").read()
    assert b"x264 - core" not in data and b"Lavf" not in data
    assert inspect.getsource(CF.sound).count("*SH.CLEAN") == 3
