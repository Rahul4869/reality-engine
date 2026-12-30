"""What a stranger's hunt found on the story road (24 Dec 2026): money, lost days, silence, seams. Each of these was seen red on b2abcb43. Offline only."""
import copy, datetime as dt, json, os
import pytest
from whatifs import (
    core,
    costguard as CG,
    governor as G,
    launch as LA,
    publish as PUB,
    publicdoor as DOOR,
    release as REL,
    sellers as SL,
    shorts2 as SH,
    storypics as SP,
    storyrun as STR,
    storyshort as ST,
    storyvoice as SV,
)
NOW = dt.datetime(2026, 12, 24, 12, 0, tzinfo=dt.timezone.utc)
H = lambda n: dt.timedelta(hours=n)

def _story(i=1):
    return copy.deepcopy(ST.first_list()[i])

def _shipped_story(setting):
    for k in (
        "STORY_ON",
        "STORY_VIEW_ON",
        "STORY_DRAW_ON",
        "STORY_UGLY_ON",
        "STORY_RETELL_ON",
        "STORY_MARKS_ON",
        "STORY_SECOND_WORDS_ON",
        "STORY_SECOND_READER_ON",
        "STORY_HOLD_HEAVY_ON",
        "STORY_FRAMES_ON",
    ):
        setting(k, "TRUE")
    setting("STORY_FILM_MAX_INR", "450")
    setting("FREE_MOTION_ON", "FALSE")
    setting("RELEASE_SHEET_ON", "TRUE")
    setting("PUBLIC_GAP_H", "20")

def _png(path):
    from PIL import Image
    Image.new("RGB", (64, 112), (120, 140, 160)).save(path)
    return str(path)

def _mp4(path):
    path.write_bytes(b"\x00\x00\x00\x18ftypmp42")
    return str(path)

def _seed_made_story(sid="SHHAND", yt_id="", status="UPLOAD_WAITING (the pipeline is paused)", slate="story:stop-time"):
    row = {
        "ts": core.iso(NOW - H(2)),
        "made": core.iso(NOW - H(2)),
        "id": sid,
        "kind": "short",
        "title": "What If You Could Stop Time?",
        "format": "D",
        "status": status,
        "yt_id": yt_id,
        "slate": slate,
        "checks": "pass",
        "script": "Time stops for one minute.",
        "file": "drive:fake",
        "sha": "abc",
    }
    core.store().append("Specials", [row])
    core.store().append("Ladder", [{"id": sid, "kind": "short", "state": "MADE", "yt_id": "", "ts": core.iso(NOW - H(2))}])
    return row

def _allow_run(monkeypatch):
    monkeypatch.setattr(LA, "uploads_open", lambda *a, **k: True)
    monkeypatch.setattr(REL, "no_way_up", lambda *a, **k: "")
    monkeypatch.setattr(DOOR, "may_start", lambda *a, **k: (True, ""))
    monkeypatch.setattr(SH, "cadence", lambda *a, **k: (True, ""))
    monkeypatch.setattr(STR, "_voice_cell", lambda: "")
    monkeypatch.setattr(STR, "_pays", lambda *a, **k: (True, ""))
    monkeypatch.setattr(G, "film_holds", lambda *a, **k: True)

# 1. [E / A / B] posted_by_hand vs release._by_hand: a queued story posted by hand is not blocked from re-upload
def test_01_posted_by_hand_blocks_reupload_even_when_release_sheet_row_exists(setting, monkeypatch):
    from whatifs import shown as SHOWN
    _shipped_story(setting)
    sid = "SHHAND01"
    vid = "AbCdEfGhIjK"
    _seed_made_story(sid=sid, yt_id=f"https://www.youtube.com/shorts/{vid}")
    REL.queue(sid, NOW - H(1))
    monkeypatch.setattr(SHOWN, "_ask", lambda ids: {vid: {"status": {"privacyStatus": "public"}, "snippet": {"publishedAt": core.iso(NOW - H(1))}}})
    assert SH.posted_by_hand(NOW) == 1
    row = REL._short_row(sid)
    assert row["status"] == "POSTED" and row["yt_id"] == vid
    assert REL.rule(sid) == "it was posted by hand already"

# 2. [A] StandIn.anew() wipes already-paid clips from c["clip"] and sets anew=True BEFORE checking STR.rest()
def test_02_anew_does_not_wipe_paid_clips_when_rest_refuses(setting, monkeypatch, tmp_path):
    _shipped_story(setting)
    st = _story(1)
    ep = "SHANEW01"
    wd = tmp_path / "wd"
    wd.mkdir()
    p1 = _png(wd / "p1.png")
    c2 = _mp4(wd / "c2.mp4")
    c3 = _mp4(wd / "c3.mp4")
    fine = {"faults": [], "appeal": 8.0, "draw": ""}
    SP._FILM.pop(ep, None)
    by = [SP.StandIn(ep, str(wd))]
    SP._counted(by, st, ep, {1: (p1, fine)}, {2: (c2, fine), 3: (c3, fine)})
    SP._count(ep)["by"] = "clip_heygen_768_5s"
    monkeypatch.setattr(STR, "rest", lambda *a, **k: (False, "no money left"))
    with pytest.raises(SP.Held):
        by[0].anew()
    assert set(SP._count(ep)["clip"]) == {2, 3}
    assert SP._count(ep)["anew"] is False
    SP._FILM.pop(ep, None)

# 3. [A / E] StandIn._buy stores Unsettled in c["gone"] without maker kind, blocking the second maker in anew()
def test_03_unsettled_from_first_clip_maker_does_not_block_second_maker_after_anew(setting, monkeypatch, tmp_path):
    _shipped_story(setting)
    st = _story(1)
    ep = "SHGONE01"
    wd = tmp_path / "wd"
    wd.mkdir()
    pic = _png(wd / "pic.png")
    k = ST.filmed(st)[0]
    SP._FILM.pop(ep, None)
    si = SP.StandIn(ep, str(wd))
    SP._counted([si], st, ep, {}, {})
    SP._count(ep).update(by="clip_heygen_768_5s", most=5000.0, asked=True)
    asked = []
    def fake_buy(kind, text, ep_, path, **kw):
        asked.append(kind)
        if kind == "clip_heygen_768_5s":
            raise SL.Unsettled("timeout")
        _mp4(tmp_path / "wd" / os.path.basename(path))
        return path
    monkeypatch.setattr(SL, "buy", fake_buy)
    monkeypatch.setattr(STR, "rest", lambda *a, **k: (True, ""))
    assert si.clips([(k, "moves", 2.0)], {k: pic}) == {}
    assert asked == ["clip_heygen_768_5s"]
    si.anew()
    got = si.clips([(k, "moves", 2.0)], {k: pic})
    assert k in got and "clip_h3turbo_768_3s" in asked
    SP._FILM.pop(ep, None)

# 4. [A] storyshort.write() second-reader mend accepts a BROKEN third draft over a clean rewrite
def test_04_second_reader_mend_rejects_broken_third_draft(setting, monkeypatch):
    _shipped_story(setting)
    setting("STORY_FILM_MAX_INR", "0")      # its old story has 15 pictures and 16 clips: dear, and not what is asked here
    setting("STORY_SECOND_WORDS_ON", "FALSE")
    setting("STORY_DRAW_ON", "FALSE")
    setting("STORY_RETELL_ON", "FALSE")
    clean = _story(1)
    clean.pop("id", None)
    clean["title"] = "What If Every Clock Ran Only While You Smiled?"
    clean["other_title"] = "What If Time Moved When You Smiled?"
    clean["core"] = {"want": "keep his secret", "choice": "he tells her", "cost": "he loses her trust", "ending": "she walks away"}
    broken = copy.deepcopy(clean)
    broken["beats"][0]["shots"][0]["start"] += " holding a bloody knife"
    assert ST.broken(ST.faults(clean)) == []
    assert ST.broken(ST.faults(broken)) != []
    calls = {"draft": 0}
    def fake_draft(prompt, ep):
        calls["draft"] += 1
        return (copy.deepcopy(clean if calls["draft"] <= 2 else broken), [])
    def fake_judge(st, ep, told=(), role="jury"):
        if role == "jury":
            return ([("thumb", "beat 1 slow")], 0, "")
        return ([("untrue", "beat 2: narrator says something untrue")], 0, "")
    monkeypatch.setattr(ST, "past", lambda *a, **k: [])
    monkeypatch.setattr(ST, "_draft", fake_draft)
    monkeypatch.setattr(ST, "judge", fake_judge)
    st, _notes = ST.write("SHWR01", now=NOW)
    assert ST.broken(ST.faults(st)) == []

# 5. [C / A / B] release.records() swallows Sheet errors and falsely closes stop alarms
def test_05_release_records_error_does_not_report_youtube_clear_or_close_alarms(setting, monkeypatch):
    from whatifs import notify as NT
    _shipped_story(setting)
    monkeypatch.setattr(LA, "uploads_open", lambda *a, **k: True)
    REL._save("SHW1", "youtube", NOW - H(30), state=REL.RETRY, note="waiting: YouTube 503")
    REL._save("SHW2", "youtube", NOW - H(28), state=REL.RETRY, note="waiting: YouTube 503")
    closed = []
    monkeypatch.setattr(NT, "close_key", lambda k, *a, **kw: closed.append(k))
    real_rows = core.store().rows
    def flaky(tab):
        if tab == REL.TAB:
            raise RuntimeError("Sheets 503 transient outage")
        return real_rows(tab)
    monkeypatch.setattr(core.store(), "rows", flaky)
    REL.way_up_tell(NOW)
    assert closed == []

# 6. [A] storyshort.write_ahead() month's-money fallback drops idea id, re-buying the same owner idea
def test_06_write_ahead_stock_fallback_marks_owner_idea_done(setting, monkeypatch):
    from whatifs.org import finance as FIN
    _shipped_story(setting)
    setting("STORY_AHEAD_N", "30")
    idea = {"id": "owner-idea-99", "wish": "What if your shadow kept your promises?"}
    st = _story(1)
    st.pop("id", None)
    monkeypatch.setattr(ST, "open_idea", lambda: idea)
    monkeypatch.setattr(ST, "ready_n", lambda *a: 0)
    monkeypatch.setattr(ST, "_stock_due", lambda *a: True)
    monkeypatch.setattr(FIN, "wide_run", lambda *a, **k: ("closed", "no credit lane"))
    monkeypatch.setattr(ST, "write", lambda *a, **k: (copy.deepcopy(st), []))
    out = ST.write_ahead(NOW)
    assert out["written"] == 1
    saved = json.loads(ST.rows("ahead")[0]["json"])
    assert saved.get("idea") == idea["id"]

# 7. [A] storypics.save() discards already-paid character sheets when a second sheet fails (first=False)
def test_07_save_keeps_paid_character_sheet_when_frame_zero_fails_with_first_false(setting, monkeypatch, tmp_path):
    _shipped_story(setting)
    st = _story(1)
    ep = "SHSHEET01"
    wd = tmp_path / "wd"
    wd.mkdir()
    _png(wd / "sheet_TOM.png")
    SP._FILM.pop(ep, None)
    SP._count(ep)
    uploaded = []
    monkeypatch.setattr(PUB, "drive_upload", lambda p, n, **kw: uploaded.append(n) or ("fid1", "url1"))
    SP.save(st, ep, str(wd), shelf=False, first=False)
    assert uploaded and ST.rows(SP.PAID)
    SP._FILM.pop(ep, None)

# 8. [A] storypics.ahead() discards already-paid character sheets when picture drawing yields none
def test_08_ahead_saves_paid_character_sheets_even_if_zero_pictures_finish(setting, monkeypatch, tmp_path):
    _shipped_story(setting)
    st = _story(1)
    ep = "SHAHEAD01"
    wd = tmp_path / "wd"
    wd.mkdir()
    SP._FILM.pop(ep, None)
    saved = []
    def fake_pages(st_, ep_, wd_, by_, ks_):
        _png(wd / "sheet_TOM.png")
        return {k: str(wd / "sheet_TOM.png") for k in ks_}
    monkeypatch.setattr(SP, "back", lambda *a: None)
    monkeypatch.setattr(SP, "_pages", fake_pages)
    monkeypatch.setattr(SP, "_drawn", lambda *a, **k: {})
    monkeypatch.setattr(SP, "save", lambda *a, **k: saved.append(True))
    assert SP.ahead(st, ep, str(wd)) == 0
    assert saved
    SP._FILM.pop(ep, None)

# 9. [A / B] storyrun._run throws away paid first picture and logs FAILED when SV.speak raises ST.Held
def test_09_run_keeps_first_picture_and_marks_held_when_storyvoice_raises_held(setting, monkeypatch):
    _shipped_story(setting)
    _allow_run(monkeypatch)
    st = _story(1)
    monkeypatch.setattr(ST, "story", lambda *a, **k: ST.script(st))
    monkeypatch.setattr(SP, "back", lambda *a: None)
    monkeypatch.setattr(SP, "frame_zero", lambda s, ep, wd: (s, {"status": "pass", "why": ""}))
    monkeypatch.setattr(SV, "speak", lambda *a, **k: (_ for _ in ()).throw(ST.Held("its words need 64.0 s: 59.5 s is the most")))
    kept = []
    monkeypatch.setattr(SP, "save", lambda *a, **k: kept.append(True))
    res = STR.run(force=True, publish=False, now=NOW)
    assert res["ok"] is False
    row = core.store().rows("Specials")[-1]
    assert kept, f"paid first picture thrown away (status={row['status']})"
    assert row["status"].startswith("HELD"), row["status"]

# 10. [A] storyrun._run throws away paid first picture / sheets if frame_zero raises non-Held exception
def test_10_run_saves_paid_work_when_frame_zero_raises_non_held_error(setting, monkeypatch):
    _shipped_story(setting)
    _allow_run(monkeypatch)
    st = _story(1)
    monkeypatch.setattr(ST, "story", lambda *a, **k: ST.script(st))
    monkeypatch.setattr(SP, "back", lambda *a: None)
    monkeypatch.setattr(SP, "frame_zero", lambda *a, **k: (_ for _ in ()).throw(TimeoutError("STRG.first timed out")))
    kept = []
    monkeypatch.setattr(SP, "save", lambda *a, **k: kept.append(True))
    res = STR.run(force=True, publish=False, now=NOW)
    assert res["ok"] is False
    assert kept, "paid sheet / picture 1 lost on non-Held exception in frame_zero"

# 11. [A] storyrun.carried() and governor.TRIAL_AFTER omit story_looks, cover, ugly_film, film_marks, four_frames, story_view
def test_11_carried_and_trial_after_include_all_story_non_clip_costs(setting):
    _shipped_story(setting); setting("REPEAT_JUDGES_ON", "TRUE")      # V1 (29 Dec 2026): the silent looks cost nothing; here they are asked
    L = {x["key"]: x["inr"] for x in CG.lines("short", fmt="D")}
    most = core.S("STORY_FILM_MAX_INR", float)
    non_visual = sum(v for k, v in L.items() if k not in ("hero_clips", "pictures", "rented_machine"))
    u = core.S("USD_INR", float)
    from whatifs import looks as LK
    safe_room = (most - G.TRIAL_END_INR - G.TRIAL_ORDER_INR - non_visual) / (1 + STR.AGAIN) - STR.MEAN["people"] * LK.plan_usd() * u
    assert STR.carried() <= safe_room + 0.01, f"carried()={STR.carried():.2f} > safe={safe_room:.2f} (omits {[k for k in ('story_looks', 'ugly_film', 'story_view', 'film_marks', 'four_frames', 'cover') if k in L]})"
    for key in ("story_view", "film_marks", "four_frames", "cover"):
        assert key in G.TRIAL_AFTER, f"{key} missing from governor.TRIAL_AFTER"
    assert not {"story_looks", "ugly_film"} & set(G.TRIAL_AFTER), "paid while the film is made: kept back for after it as well, their money would be asked for twice"

# 12. [B] TRIAL_KEPT and VOICE_WAITING count toward the 72-hour SHORT_STOP_AFTER breaker in shorts2.cadence()
def test_12_trial_kept_and_voice_waiting_do_not_trip_shorts_breaker(setting):
    _shipped_story(setting)
    setting("REPAIR_LOOP_ON", "TRUE")
    setting("SHORT_STOP_AFTER", "3")
    setting("SHORT_STOP_WAIT_H", "72")
    setting("RESUMED_AT", core.iso(NOW - H(10)))
    core.store().append(
        "Specials",
        [
            {"id": "SHTRIAL", "kind": "short", "format": "D", "ts": core.iso(NOW - H(9)), "made": core.iso(NOW - H(9)), "status": SH.TRIAL_KEPT, "slate": "story:shoes"},
            {"id": "SHFAIL1", "kind": "short", "format": "D", "ts": core.iso(NOW - H(8)), "made": "", "status": "FAILED (timeout)", "slate": "story:a"},
            {"id": "SHVW1", "kind": "short", "format": "D", "ts": core.iso(NOW - H(7)), "made": "", "status": SH.VOICE_WAITING + " (voiced again in 1 h)", "slate": "story:b", "draft": "{}"},
        ],
    )
    ok, why = SH.cadence(NOW)
    assert "3 Shorts in a row were held or crashed" not in why, why

# 13. [A / B] storyshort.ready_n() and _room() count a failed, unmade try as already told
def test_13_failed_first_try_does_not_reduce_ready_n_or_free_shelf_room(setting, monkeypatch):
    _shipped_story(setting)
    setting("STORY_FILM_MAX_INR", "0")      # its old story has 15 pictures and 16 clips: dear, and not what is asked here
    setting("STORY_AHEAD_N", "1")
    st = _story(1)
    st["id"] = "ready-story-1"
    monkeypatch.setattr(ST, "first_list", lambda: [])
    ST.keep(st, "", kind="ahead", now=NOW - H(2))
    assert ST._room() == 0
    before = ST.ready_n(NOW)
    core.store().append("Specials", [{"id": "SHF1", "kind": "short", "format": "D", "ts": core.iso(NOW - H(1)), "made": "", "status": "FAILED (seller down)", "slate": "story:ready-story-1"}])
    ST.keep(st, "SHF1", ["seller down"], NOW - H(1), kind="story")
    assert ST.first(NOW)["id"] == "ready-story-1"
    assert ST.ready_n(NOW) == before
    assert ST._room() == 0

# 14. [D / A] storyrun._mended() replaces a film that passed story_film/story_sound with a failing film2
def test_14_understood_does_not_replace_passing_film_with_one_that_fails_film_or_sound(setting, monkeypatch, tmp_path):
    _shipped_story(setting)
    from whatifs import storyview as VIEW
    st = _story(1)
    wd = tmp_path / "wd"
    wd.mkdir()
    p1 = wd / "SHU01.mp4"
    _mp4(p1)
    made1 = {"path": str(p1), "seconds": 40.0, "clips": 5, "pictures": 8, "loop_diff": 0.0, "cover": "", "sound": "story", "score": {}, "stems": {}, "master": {}, "left_out": []}
    gf1 = {"ok": False, "failed": [("short_stranger", "missed")], "rows": [], "lost": {"status": "fail", "lost": ["happened"], "answer": {}}}
    two = copy.deepcopy(st)
    two["beats"][1]["shots"][0]["start"] += " brighter"
    v = {"secs": [2.5] * len(ST.shots(st)), "clock": [], "timeline": {"units": []}}
    pl = {"shots": [{"i": i, "picture": ""} for i in range(len(ST.shots(st)))], "seconds": 40.0}
    rec = {"id": "SHU01", "stranger": ""}
    gf2 = {"ok": False, "failed": [("story_sound", "its music bed is missing from the finished file")], "rows": [], "lost": None}
    monkeypatch.setattr(VIEW, "anew", lambda *a, **k: two)
    monkeypatch.setattr(SP, "once_more", lambda *a, **k: True)
    monkeypatch.setattr(SP, "make", lambda *a, **k: {"clips": [], "pictures": [], "stood_in": [], "uncut": {}})
    setting("PAUSED", "FALSE"); films = []
    monkeypatch.setattr(STR, "film", lambda *a, **k: (films.append("film2"), dict(made1, path=str(p1), tag="film2"))[1])
    monkeypatch.setattr(STR, "judged", lambda *a, **k: gf2)
    monkeypatch.setattr(ST, "reopened", lambda *a, **k: None)
    sc = dict(ST.script(st), frame_zero={"status": "pass"})
    _st, _sc, out_made, out_gf = STR._mended(st, sc, made1, gf1, v, pl, {}, rec, "SHU01", str(wd), []); assert films == ["film2"]      # the second film was really made
    assert ("story_sound", "its music bed is missing from the finished file") not in out_gf["failed"]

# 15. [A / E] storyrun.py:383-384 + storypics.py:568: VOICE_WAITING saves first.png/first.json without back.json["pictures"], so PICS.paid() omits shot 1 and est2/need double-count it
def test_15_voice_waiting_resume_does_not_double_count_saved_first_picture(setting, monkeypatch, tmp_path):
    _shipped_story(setting)
    st = _story(1)
    ep = "SHVWRESUME"
    wd = tmp_path / "wd"
    wd.mkdir()
    _png(wd / f"{SP.FIRST}.png")
    (wd / f"{SP.FIRST}.json").write_text(json.dumps({"start": ST.shots(st)[0]["start"], "said": {"faults": [], "appeal": 8.0, "draw": ""}, "tally": {"looked": 1, "again": 0}}))
    SP._FILM.pop(ep, None)
    SP._count(ep)
    saved_zip = {}
    def fake_upload(path, name, **kw):
        saved_zip["path"] = str(tmp_path / "remote.zip")
        import shutil
        shutil.copyfile(path, saved_zip["path"])
        return ("fid-vw", "url-vw")
    monkeypatch.setattr(PUB, "drive_upload", fake_upload)
    monkeypatch.setattr(PUB, "drive_download", lambda fid, dst: __import__("shutil").copyfile(saved_zip["path"], dst))
    SP.save(st, ep, str(wd), shelf=False)
    wd2 = tmp_path / "wd2"
    wd2.mkdir()
    SP.back(st, str(wd2))
    p_, _c = SP.paid(st, [2.5] * len(ST.shots(st)), str(wd2))
    assert 1 in p_, f"shot 1 omitted from PICS.paid() after VOICE_WAITING save/back (got {p_})"
    SP._FILM.pop(ep, None)

# --- Suspected items S1-S7 ---

# 16. [S1 / A] storyrun.py:407: CG.reconcile runs before _mended() and COVER.finish(), omitting their visual costs
def test_16_reconcile_runs_after_understood_and_cover_finish(setting, monkeypatch, tmp_path):
    from whatifs import storycover as COVER
    _shipped_story(setting)
    setting("STORY_FILM_MAX_INR", "1000")
    _allow_run(monkeypatch)
    st = _story(1)
    order = []
    p1 = _mp4(tmp_path / "ep.mp4")
    c1 = _png(tmp_path / "cover.jpg")
    made = {"path": p1, "seconds": 40.0, "clips": 5, "pictures": 8, "loop_diff": 0.0, "cover": c1, "sound": "story", "score": {}, "stems": {}, "master": {}, "left_out": []}
    monkeypatch.setattr(ST, "story", lambda *a, **k: ST.script(st))
    monkeypatch.setattr(SP, "back", lambda *a: None)
    monkeypatch.setattr(SP, "frame_zero", lambda s, ep, wd: (s, {"status": "pass", "why": ""}))
    clock = [{"beat": k, "start": i * 2.5, "end": (i + 1) * 2.5} for i, k in enumerate(k for k, b in enumerate(st["beats"], 1) for _x in b["shots"])]
    monkeypatch.setattr(SV, "speak", lambda *a, **k: {"wav": p1, "seconds": 40.0, "secs": [2.5] * len(clock), "clock": clock, "timeline": {"units": [{"text": "hi", "start": 0.0, "end": 1.0, "speaker": "NARRATOR", "beat": 0, "words": []}]}})
    monkeypatch.setattr(SP, "free", lambda *a, **k: False)
    monkeypatch.setattr(SP, "paid", lambda *a, **k: ({}, {}))
    monkeypatch.setattr(SP, "make", lambda *a, **k: {"clips": [], "pictures": [], "by_code": [], "looked": 0, "again": 0, "soft": {}, "stood_in": [], "uncut": {}})
    monkeypatch.setattr(SP, "spent", lambda *a, **k: None)
    monkeypatch.setattr(STR, "film", lambda *a, **k: dict(made))
    monkeypatch.setattr(STR, "judged", lambda *a, **k: {"ok": False, "failed": [("short_stranger", "missed")], "rows": [], "lost": {"status": "fail", "lost": ["happened"], "answer": {}}})
    monkeypatch.setattr(STR, "_mended", lambda *a, **k: (order.append("understood"), (a[0], a[1], a[2], {"ok": True, "failed": [], "rows": [], "lost": None}))[1])
    monkeypatch.setattr(COVER, "finish", lambda *a, **k: (order.append("cover"), (c1, None))[1])
    monkeypatch.setattr(CG, "reconcile", lambda *a, **k: order.append("reconcile"))
    monkeypatch.setattr(SH, "_keep_master", lambda *a, **k: {"file": "drive:x", "sha": "abc"})
    monkeypatch.setattr(SH, "_hand_over", lambda *a, **k: {"status": "UPLOAD_WAITING"})
    monkeypatch.setattr(SH, "_not_checked", lambda *a, **k: False)
    monkeypatch.setattr(STR, "_over", STR._over)
    res = STR.run(force=True, publish=False, now=NOW)
    assert res["ok"] is True
    assert "reconcile" in order
    assert order.index("reconcile") > order.index("understood") and order.index("reconcile") > order.index("cover"), order


# 18. [S3 / D] storyrun.py:422,429: _mended() backs up only ep.mp4, leaving overwritten cover/stems on revert
def test_18_understood_restores_cover_and_stems_when_film2_fails(setting, monkeypatch, tmp_path):
    _shipped_story(setting)
    from whatifs import storyview as VIEW
    st = _story(1)
    wd = tmp_path / "wd"
    wd.mkdir()
    p1 = wd / "SHU02.mp4"
    cov = wd / "cover.jpg"
    bed = wd / "bed.wav"
    _mp4(p1)
    cov.write_bytes(b"COVER_V1")
    bed.write_bytes(b"BED_V1")
    made1 = {"path": str(p1), "seconds": 40.0, "clips": 5, "pictures": 8, "loop_diff": 0.0, "cover": str(cov), "sound": "story", "score": {}, "stems": {"bed": str(bed)}, "master": {}, "left_out": []}
    gf1 = {"ok": False, "failed": [("short_stranger", "missed")], "rows": [], "lost": {"status": "fail", "lost": ["happened"], "answer": {}}}
    two = copy.deepcopy(st)
    two["beats"][1]["shots"][0]["start"] += " brighter"
    v = {"secs": [2.5] * len(ST.shots(st)), "clock": [], "timeline": {"units": []}}
    pl = {"shots": [{"i": i, "picture": ""} for i in range(len(ST.shots(st)))], "seconds": 40.0}
    rec = {"id": "SHU02", "stranger": ""}

    setting("PAUSED", "FALSE"); films = []
    def fail_film2(*a, **k):
        films.append("film2")
        cov.write_bytes(b"COVER_V2")
        bed.write_bytes(b"BED_V2")
        raise RuntimeError("film2 crashed")

    monkeypatch.setattr(VIEW, "anew", lambda *a, **k: two)
    monkeypatch.setattr(SP, "once_more", lambda *a, **k: True)
    monkeypatch.setattr(SP, "make", lambda *a, **k: {"clips": [], "pictures": [], "stood_in": [], "uncut": {}})
    monkeypatch.setattr(STR, "film", fail_film2)
    sc = dict(ST.script(st), frame_zero={"status": "pass"})
    STR._mended(st, sc, made1, gf1, v, pl, {}, rec, "SHU02", str(wd), []); assert films == ["film2"]
    assert cov.read_bytes() == b"COVER_V1" and bed.read_bytes() == b"BED_V1"


# 19. [S4 / A] storypics.py:339: non-Unsettled SL.buy error refunds c["spent"] but leaves (what, key) in c["tried"]
def test_19_non_unsettled_buy_failure_clears_tried_so_reserve_stays_intact(setting, monkeypatch, tmp_path):
    _shipped_story(setting)
    st = _story(1)
    ep = "SHTRIED01"
    wd = tmp_path / "wd"
    wd.mkdir()
    k = ST.pictures(st)[0]
    SP._FILM.pop(ep, None)
    si = SP.StandIn(ep, str(wd))
    SP._counted([si], st, ep, {}, {})
    SP._count(ep).update(most=500.0, asked=True)
    monkeypatch.setattr(SL._BOOKED, "inr", None, raising=False)      # as the real buy() leaves it before it asks: an earlier test of the same process may have booked one
    monkeypatch.setattr(SL, "buy", lambda *a, **kw: (_ for _ in ()).throw(RuntimeError("503 seller busy")))
    p = si._may("pic_google", k)
    assert p is not None and ("picture", k) in SP._count(ep)["tried"]
    assert si._buy("pic_google", k, "a cat", "png", p=p) is None
    assert ("picture", k) not in SP._count(ep)["tried"]
    SP._FILM.pop(ep, None)


# 20. [S5 / D / E] storypics.py:797 + storyrun.py:403: _other_opening swaps shot 1 without updating pl["shots"][0]["picture"] or calling ST.reopened
def test_20_other_opening_in_make_updates_plan_and_calls_reopened(setting, monkeypatch, tmp_path):
    _shipped_story(setting)
    setting("STORY_FILM_MAX_INR", "1000")
    _allow_run(monkeypatch)
    st = _story(1)
    old_start = ST.shots(st)[0]["start"]
    new_start = old_start + " seen from across the street"
    monkeypatch.setattr(ST, "story", lambda *a, **k: ST.script(st))
    monkeypatch.setattr(SP, "back", lambda *a: None)
    monkeypatch.setattr(SP, "frame_zero", lambda s, ep, wd: (s, {"status": "pass", "why": ""}))
    clock = [{"beat": k, "start": i * 2.5, "end": (i + 1) * 2.5} for i, k in enumerate(k for k, b in enumerate(st["beats"], 1) for _x in b["shots"])]
    monkeypatch.setattr(SV, "speak", lambda *a, **k: {"wav": "x.wav", "seconds": 40.0, "secs": [2.5] * len(clock), "clock": clock, "timeline": {"units": []}})
    monkeypatch.setattr(SP, "free", lambda *a, **k: False)
    monkeypatch.setattr(SP, "paid", lambda *a, **k: ({}, {}))
    monkeypatch.setattr(SP, "spent", lambda *a, **k: None)

    def fake_make(s, secs, ep, wd):
        ST.shots(s)[0]["start"] = new_start
        return {"clips": [], "pictures": [], "by_code": [], "looked": 0, "again": 0, "soft": {}, "stood_in": [], "uncut": {}}

    seen = {}
    monkeypatch.setattr(SP, "make", fake_make)
    monkeypatch.setattr(STR, "film", lambda s, v, pl, *a, **k: (seen.update(pic=pl["shots"][0]["picture"]), {"path": str(tmp_path / "x.mp4"), "seconds": 40.0, "clips": 0, "pictures": 0, "loop_diff": 0.0, "cover": "", "sound": "story", "score": {}, "stems": {}, "master": {}, "left_out": []})[1])
    reopened = []
    monkeypatch.setattr(ST, "reopened", lambda s, ep, notes=(): reopened.append(ST.shots(s)[0]["start"]))
    monkeypatch.setattr(STR, "judged", lambda *a, **k: {"ok": True, "failed": [], "rows": [], "lost": None})
    monkeypatch.setattr(STR, "_over", lambda *a, **k: {"ok": True})
    STR.run(force=True, publish=False, now=NOW)
    assert seen["pic"] == new_start and reopened == [new_start]


# 21. [S6 / E] storyshort.py:1091: reopened() updates by short_id without filtering kind="story"
def test_21_reopened_updates_only_story_row_not_earlier_row_with_same_short_id(setting):
    _shipped_story(setting)
    st = _story(1)
    core.store().append(ST.TAB, [
        {"ts": core.iso(NOW - H(2)), "kind": "idea", "id": "idea-1", "short_id": "SHSAME1", "title": "old", "note": "keep me", "json": "{}"},
        {"ts": core.iso(NOW - H(1)), "kind": "story", "id": st["id"], "short_id": "SHSAME1", "title": st["title"], "note": "before", "json": json.dumps(st)},
    ])
    st2 = copy.deepcopy(st)
    st2["opened"] = "opening 2"
    ST.reopened(st2, "SHSAME1", ["updated"])
    idea = next(r for r in ST.rows("idea") if r["id"] == "idea-1")
    story_row = next(r for r in ST.rows("story") if r["short_id"] == "SHSAME1")
    assert idea["note"] == "keep me" and "updated" in story_row["note"]


# 22. [S7 / D] storymarks.py:62 + storyvoice.py:100: dropping a spare line misaligns zip(units, ...) timestamps
def test_22_storymarks_does_not_misalign_lines_after_dropped_spare_line(setting, monkeypatch):
    from whatifs import models as M, opening as OP, storymarks as MK
    _shipped_story(setting); setting("REPEAT_JUDGES_ON", "TRUE")      # V1 (29 Dec 2026): the marks are silent beside the film judge; here they are asked
    st = _story(1)
    # Mark beat 1's first line as dropped spare; build units without it
    all_lines = [(k, j, l["say"]) for k, b in enumerate(st["beats"], 1) for j, l in enumerate(b["lines"])]
    dropped = all_lines[0]
    units = [{"text": say, "start": float(i * 2), "end": float(i * 2 + 1.5), "beat": k - 1, "line_at": [k, j]} for i, (k, j, say) in enumerate(all_lines[1:])]
    # Simulate the real timeline produced by storyvoice.speak() (currently missing line_at)
    real_units = [{k: v for k, v in u.items() if k != "line_at"} for u in units]
    sampled = []
    prompts = []
    monkeypatch.setattr(OP, "_frame", lambda path, t: (sampled.append(round(t, 2)), __import__("numpy").zeros((8, 8, 3), dtype="uint8"))[1])
    monkeypatch.setattr(M, "ask_vision", lambda sys, user, *a, **k: (prompts.append(user), "{}")[1])
    MK.film("", "fake.mp4", st, real_units, "SHMK01")
    dropped_phrase = next(p["say"] for p in MK.phrases(st) if (p["beat"], p["line"]) == (dropped[0], dropped[1]))
    # Even when the dropped line is omitted, storymarks must NOT silently drop the LAST line and shift every line forward
    last_phrase = MK.phrases(st)[-1]["say"]
    assert prompts, "ask_vision was never called because len(ims) != len(ps) silently skipped marking"
    assert dropped_phrase not in prompts[0] and last_phrase in prompts[0]

# 23. (help desk) the archive of an earlier try is not written anew when nothing new was drawn, and an unreadable Release_Sheet starts no film
def test_23_an_archive_that_holds_all_of_it_is_left_alone(setting, monkeypatch, tmp_path):
    _shipped_story(setting)
    st = _story(1)
    wd = tmp_path / "wd"
    wd.mkdir()
    _png(wd / "sheet_TOM.png")
    (wd / SP.BACK).write_text('{"pictures": {}, "clips": {}, "by": "", "anew": false, "tries": []}')
    SP._FILM.pop("SHBACK01", None)
    SP._count("SHBACK01")
    uploaded = []
    monkeypatch.setattr(PUB, "drive_upload", lambda p, n, **kw: uploaded.append(n) or ("fid1", "url1"))
    SP.save(st, "SHBACK01", str(wd), first=False)
    assert uploaded == []
    SP._FILM.pop("SHBACK01", None)

def test_24_no_paid_film_starts_while_the_release_records_cannot_be_read(setting, monkeypatch):
    _shipped_story(setting)
    monkeypatch.setattr(LA, "uploads_open", lambda *a, **k: True)
    real = core.store().rows
    def flaky(tab):
        if tab == REL.TAB: raise RuntimeError("Sheets 503")
        return real(tab)
    monkeypatch.setattr(core.store(), "rows", flaky)
    assert "could not be read" in REL.no_way_up(NOW) and REL.settle(NOW) == [] and REL.unanswered(NOW) == ""
